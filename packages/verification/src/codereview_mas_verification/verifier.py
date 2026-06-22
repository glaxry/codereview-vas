"""Baseline-first, artifact-backed candidate verification."""

import hashlib
import json
import subprocess
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from uuid import UUID
from xml.etree import ElementTree

from codereview_mas_artifacts import LocalArtifactStore
from codereview_mas_contracts import (
    ArtifactKind,
    ArtifactRef,
    CheckKind,
    CheckResult,
    CheckStatus,
    PatchCandidate,
    Sensitivity,
    StaticAnalysisDelta,
    TaskId,
    TenantId,
    TestCommand,
    TestPlan,
    TestSemantic,
    TestTransition,
    ToolInvocationId,
    ToolInvocationRef,
    VerificationDecision,
    VerificationFailureKind,
    VerificationId,
    VerificationResult,
)
from codereview_mas_observability import RetentionReason, SpanName, Telemetry

from .coverage import compute_diff_coverage, parse_changed_lines
from .sandbox import CommandExecution, Sandbox
from .worktrees import WorktreeManager


@dataclass(frozen=True, slots=True)
class RegressionTest:
    path: str
    test_id: str
    content: str

    def __post_init__(self) -> None:
        path = PurePosixPath(self.path)
        if path.is_absolute() or ".." in path.parts or not self.path.endswith(".py"):
            raise ValueError("regression test path must be a workspace-relative Python file")
        if not self.path.startswith(".codereview_generated_tests/"):
            raise ValueError("regression tests must use the isolated generated-test directory")


@dataclass(frozen=True, slots=True)
class BaselineResult:
    base_sha: str
    artifact: ArtifactRef
    test_plan_artifact: ArtifactRef
    checks: tuple[CheckResult, ...]
    existing_statuses: Mapping[str, CheckStatus]
    regression_statuses: Mapping[str, CheckStatus]
    total_coverage: float
    static_findings: int


def _stable_uuid4(namespace: str, value: str) -> UUID:
    data = bytearray(hashlib.sha256(f"{namespace}\0{value}".encode()).digest()[:16])
    data[6] = (data[6] & 0x0F) | 0x40
    data[8] = (data[8] & 0x3F) | 0x80
    return UUID(bytes=bytes(data))


class Phase2Verifier:
    def __init__(
        self,
        *,
        repository: Path,
        worktree_root: Path,
        artifact_store: LocalArtifactStore,
        sandbox: Sandbox,
        telemetry: Telemetry | None = None,
    ) -> None:
        self._worktrees = WorktreeManager(repository, worktree_root)
        self._artifacts = artifact_store
        self._sandbox = sandbox
        self._results: dict[str, VerificationResult] = {}
        self._baselines: dict[str, BaselineResult] = {}
        self._lock = threading.RLock()
        self._telemetry = telemetry

    def active_worktrees(self) -> tuple[Path, ...]:
        return self._worktrees.active_worktrees()

    def run_baseline(
        self,
        *,
        tenant_id: TenantId,
        task_id: TaskId,
        plan: TestPlan,
        regression_tests: Sequence[RegressionTest],
    ) -> BaselineResult:
        key = self._baseline_key(task_id, plan, regression_tests)
        with self._lock:
            cached = self._baselines.get(key)
        if cached is not None:
            return cached
        with self._worktrees.allocate(f"baseline-{key[:16]}", plan.base_sha) as workspace:
            phase_dir = workspace / ".phase2"
            phase_dir.mkdir()
            checks, executions = self._run_plan(workspace, tenant_id, plan)
            static_findings = _static_findings(plan, executions)
            existing = _read_junit(workspace / ".phase2" / "junit.xml")
            total_coverage = self._coverage_total(workspace, tenant_id)
            self._write_regression_tests(workspace, regression_tests)
            regression_check, _ = self._run_command(
                workspace,
                tenant_id,
                TestCommand(
                    command_id="baseline-regression-tests",
                    kind=CheckKind.REGRESSION_TESTS,
                    argv=(
                        "python",
                        "-m",
                        "pytest",
                        ".codereview_generated_tests",
                        "-q",
                        "--junitxml=.phase2/regression.xml",
                    ),
                    timeout_seconds=300,
                    semantic=TestSemantic.FAIL_TO_PASS,
                ),
            )
            checks = (*checks, regression_check)
            regression = _read_junit(workspace / ".phase2" / "regression.xml")
            plan_ref = self._artifacts.put_json(
                tenant_id=tenant_id,
                kind=ArtifactKind.TOOL_OUTPUT,
                sensitivity=Sensitivity.INTERNAL,
                value=plan.model_dump(mode="json"),
            )
            baseline_ref = self._artifacts.put_json(
                tenant_id=tenant_id,
                kind=ArtifactKind.VERIFICATION,
                sensitivity=Sensitivity.INTERNAL,
                value={
                    "base_sha": plan.base_sha,
                    "checks": [check.model_dump(mode="json") for check in checks],
                    "existing_statuses": {key: value.value for key, value in existing.items()},
                    "regression_statuses": {key: value.value for key, value in regression.items()},
                    "total_coverage": total_coverage,
                    "static_findings": static_findings,
                    "command_count": len(executions) + 1,
                },
            )
            result = BaselineResult(
                base_sha=plan.base_sha,
                artifact=baseline_ref,
                test_plan_artifact=plan_ref,
                checks=checks,
                existing_statuses=existing,
                regression_statuses=regression,
                total_coverage=total_coverage,
                static_findings=static_findings,
            )
        with self._lock:
            return self._baselines.setdefault(key, result)

    def verify(
        self,
        *,
        candidate: PatchCandidate,
        baseline: BaselineResult,
        plan: TestPlan,
        regression_tests: Sequence[RegressionTest],
        sandbox_image_digest: str,
        is_cancelled: Callable[[], bool] = lambda: False,
    ) -> VerificationResult:
        if self._telemetry is None:
            return self._verify(
                candidate=candidate,
                baseline=baseline,
                plan=plan,
                regression_tests=regression_tests,
                sandbox_image_digest=sandbox_image_digest,
                is_cancelled=is_cancelled,
            )
        with self._telemetry.span(
            SpanName.VERIFICATION,
            attributes={
                "tenant.id": str(candidate.tenant_id),
                "task.id": str(candidate.task_id),
                "sandbox.image_digest": sandbox_image_digest,
                "artifact.hash": candidate.diff.content_hash,
            },
            retention=RetentionReason.FAILURE,
        ):
            return self._verify(
                candidate=candidate,
                baseline=baseline,
                plan=plan,
                regression_tests=regression_tests,
                sandbox_image_digest=sandbox_image_digest,
                is_cancelled=is_cancelled,
            )

    def _verify(
        self,
        *,
        candidate: PatchCandidate,
        baseline: BaselineResult,
        plan: TestPlan,
        regression_tests: Sequence[RegressionTest],
        sandbox_image_digest: str,
        is_cancelled: Callable[[], bool] = lambda: False,
    ) -> VerificationResult:
        key = f"{candidate.diff.content_hash}:{baseline.artifact.content_hash}"
        with self._lock:
            cached = self._results.get(key)
        if cached is not None:
            return cached
        if is_cancelled():
            return self._terminal_failure(
                candidate=candidate,
                baseline=baseline,
                sandbox_image_digest=sandbox_image_digest,
                key=key,
                message="candidate verification was cancelled",
                failure_kind=VerificationFailureKind.CANCELLED,
                decision=VerificationDecision.INCONCLUSIVE,
            )
        if candidate.base_sha != baseline.base_sha or plan.base_sha != baseline.base_sha:
            return self._terminal_failure(
                candidate=candidate,
                baseline=baseline,
                sandbox_image_digest=sandbox_image_digest,
                key=key,
                message="candidate, plan and baseline base SHA differ",
                failure_kind=VerificationFailureKind.PATCH,
            )
        with self._worktrees.allocate(
            f"candidate-{str(candidate.candidate_id)[:16]}", candidate.base_sha
        ) as workspace:
            phase_dir = workspace / ".phase2"
            phase_dir.mkdir()
            apply_error = self._apply_candidate(workspace, candidate)
            if apply_error is not None:
                return self._terminal_failure(
                    candidate=candidate,
                    baseline=baseline,
                    sandbox_image_digest=sandbox_image_digest,
                    key=key,
                    message=apply_error,
                    failure_kind=VerificationFailureKind.PATCH,
                )
            if is_cancelled():
                return self._terminal_failure(
                    candidate=candidate,
                    baseline=baseline,
                    sandbox_image_digest=sandbox_image_digest,
                    key=key,
                    message="candidate verification was cancelled",
                    failure_kind=VerificationFailureKind.CANCELLED,
                    decision=VerificationDecision.INCONCLUSIVE,
                )
            checks, executions = self._run_plan(workspace, candidate.tenant_id, plan)
            candidate_static_findings = _static_findings(plan, executions)
            static_delta = StaticAnalysisDelta(
                baseline_findings=baseline.static_findings,
                candidate_findings=candidate_static_findings,
                new_findings=max(0, candidate_static_findings - baseline.static_findings),
                resolved_findings=max(0, baseline.static_findings - candidate_static_findings),
            )
            existing = _read_junit(workspace / ".phase2" / "junit.xml")
            self._write_regression_tests(workspace, regression_tests)
            regression_check, _ = self._run_command(
                workspace,
                candidate.tenant_id,
                TestCommand(
                    command_id="candidate-regression-tests",
                    kind=CheckKind.REGRESSION_TESTS,
                    argv=(
                        "python",
                        "-m",
                        "pytest",
                        ".codereview_generated_tests",
                        "-q",
                        "--junitxml=.phase2/regression.xml",
                    ),
                    timeout_seconds=300,
                    semantic=TestSemantic.FAIL_TO_PASS,
                ),
            )
            regression = _read_junit(workspace / ".phase2" / "regression.xml")
            coverage_check, _ = self._run_command(
                workspace,
                candidate.tenant_id,
                TestCommand(
                    command_id="candidate-coverage",
                    kind=CheckKind.COVERAGE,
                    argv=(
                        "python",
                        "-m",
                        "coverage",
                        "run",
                        "--branch",
                        "-m",
                        "pytest",
                        "tests",
                        ".codereview_generated_tests",
                        "-q",
                    ),
                    timeout_seconds=300,
                    semantic=TestSemantic.PASS_TO_PASS,
                ),
            )
            coverage_json_check, _ = self._run_command(
                workspace,
                candidate.tenant_id,
                TestCommand(
                    command_id="coverage-json",
                    kind=CheckKind.DIFF_COVERAGE,
                    argv=("python", "-m", "coverage", "json", "-o", ".phase2/coverage.json"),
                    timeout_seconds=60,
                ),
            )
            all_checks = (*checks, regression_check, coverage_check, coverage_json_check)
            coverage = None
            coverage_path = workspace / ".phase2" / "coverage.json"
            if coverage_path.is_file():
                report = json.loads(coverage_path.read_text(encoding="utf-8"))
                coverage = compute_diff_coverage(
                    parse_changed_lines(self._artifacts.get_bytes(candidate.diff).decode()),
                    report,
                    baseline_total=baseline.total_coverage,
                )
            transitions = _transitions(
                baseline.existing_statuses,
                existing,
                baseline.regression_statuses,
                regression,
            )
            new_failures = {
                test_id
                for test_id, status in existing.items()
                if status is CheckStatus.FAILED
                and baseline.existing_statuses.get(test_id) is not CheckStatus.FAILED
            }
            facts_complete = coverage is not None and all(
                check.status is not CheckStatus.ERROR for check in all_checks
            )
            f2p = bool(regression) and all(
                baseline.regression_statuses.get(test_id) is CheckStatus.FAILED
                and status is CheckStatus.PASSED
                for test_id, status in regression.items()
            )
            coverage_gate = (
                coverage is not None
                and coverage.diff_line_coverage >= 1.0
                and coverage.diff_branch_coverage >= 1.0
            )
            static_gate = static_delta.new_findings == 0
            hard_gate = (
                facts_complete
                and coverage_gate
                and static_gate
                and f2p
                and not new_failures
                and all(
                    check.status is CheckStatus.PASSED
                    for check in all_checks
                    if check.kind
                    in {
                        CheckKind.SYNTAX,
                        CheckKind.REGRESSION_TESTS,
                        CheckKind.DIFF_COVERAGE,
                    }
                )
            )
            budget_exhausted = any(
                check.failure_kind is VerificationFailureKind.BUDGET for check in all_checks
            )
            if hard_gate:
                decision = VerificationDecision.PASS
                failure_kind = None
            elif budget_exhausted:
                decision = VerificationDecision.BUDGET_EXHAUSTED
                failure_kind = VerificationFailureKind.BUDGET
            elif not facts_complete:
                decision = VerificationDecision.INCONCLUSIVE
                failure_kind = VerificationFailureKind.INFRASTRUCTURE
            else:
                decision = VerificationDecision.FAIL
                failure_kind = VerificationFailureKind.TEST
            result_ref = self._artifacts.put_json(
                tenant_id=candidate.tenant_id,
                kind=ArtifactKind.VERIFICATION,
                sensitivity=Sensitivity.INTERNAL,
                value={
                    "candidate_id": str(candidate.candidate_id),
                    "checks": [check.model_dump(mode="json") for check in all_checks],
                    "transitions": [item.model_dump(mode="json") for item in transitions],
                    "coverage": coverage.model_dump(mode="json") if coverage else None,
                    "static_analysis": static_delta.model_dump(mode="json"),
                    "decision": decision.value,
                },
            )
            result = VerificationResult(
                verification_id=VerificationId(_stable_uuid4("verification", key)),
                tenant_id=candidate.tenant_id,
                task_id=candidate.task_id,
                candidate_id=candidate.candidate_id,
                base_sha=candidate.base_sha,
                baseline=baseline.artifact,
                test_plan=baseline.test_plan_artifact,
                result=result_ref,
                sandbox_image_digest=sandbox_image_digest,
                checks=all_checks,
                test_transitions=transitions,
                coverage=coverage,
                static_analysis=static_delta,
                hard_gate_passed=hard_gate,
                decision=decision,
                failure_kind=failure_kind,
                completed_at=datetime.now(UTC),
            )
        with self._lock:
            return self._results.setdefault(key, result)

    def _run_plan(
        self, workspace: Path, tenant_id: TenantId, plan: TestPlan
    ) -> tuple[tuple[CheckResult, ...], tuple[CommandExecution, ...]]:
        checks: list[CheckResult] = []
        executions: list[CommandExecution] = []
        for command in plan.commands:
            check, execution = self._run_command(workspace, tenant_id, command)
            checks.append(check)
            executions.append(execution)
        return tuple(checks), tuple(executions)

    def _run_command(
        self, workspace: Path, tenant_id: TenantId, command: TestCommand
    ) -> tuple[CheckResult, CommandExecution]:
        infrastructure_error = False
        try:
            execution = self._sandbox.execute(workspace, command)
        except (OSError, RuntimeError) as error:
            infrastructure_error = True
            execution = CommandExecution(
                argv=command.argv,
                exit_code=-1,
                duration_ms=0,
                stdout="",
                stderr=str(error),
            )
        output = self._artifacts.put_json(
            tenant_id=tenant_id,
            kind=ArtifactKind.TOOL_OUTPUT,
            sensitivity=Sensitivity.INTERNAL,
            value={
                "argv": execution.argv,
                "exit_code": execution.exit_code,
                "duration_ms": execution.duration_ms,
                "stdout": execution.stdout,
                "stderr": execution.stderr,
                "timed_out": execution.timed_out,
            },
        )
        if infrastructure_error:
            status = CheckStatus.ERROR
            failure = VerificationFailureKind.INFRASTRUCTURE
        elif execution.timed_out:
            status = CheckStatus.ERROR
            failure = VerificationFailureKind.BUDGET
        elif execution.exit_code == 0:
            status = CheckStatus.PASSED
            failure = None
        else:
            status = CheckStatus.FAILED
            failure = VerificationFailureKind.TEST
        tool_name = command.argv[0]
        check = CheckResult(
            check_id=command.command_id,
            kind=command.kind,
            status=status,
            duration_ms=execution.duration_ms,
            output=output,
            failure_kind=failure,
            tool=ToolInvocationRef(
                invocation_id=ToolInvocationId(
                    _stable_uuid4("tool-invocation", f"{output.content_hash}:{command.command_id}")
                ),
                tool_name=tool_name,
                tool_version="1.0.0-phase2",
            ),
            exit_code=execution.exit_code,
        )
        return check, execution

    def _coverage_total(self, workspace: Path, tenant_id: TenantId) -> float:
        check, _ = self._run_command(
            workspace,
            tenant_id,
            TestCommand(
                command_id="baseline-coverage-json",
                kind=CheckKind.DIFF_COVERAGE,
                argv=("python", "-m", "coverage", "json", "-o", ".phase2/coverage.json"),
                timeout_seconds=60,
            ),
        )
        path = workspace / ".phase2" / "coverage.json"
        if check.status is not CheckStatus.PASSED or not path.is_file():
            return 0.0
        report = json.loads(path.read_text(encoding="utf-8"))
        totals = report.get("totals", {})
        return float(totals.get("percent_covered", 0.0)) / 100.0

    def _apply_candidate(self, workspace: Path, candidate: PatchCandidate) -> str | None:
        for target in candidate.target_blobs:
            actual = subprocess.run(
                ["git", "rev-parse", f"HEAD:{target.path}"],
                cwd=workspace,
                check=False,
                capture_output=True,
                text=True,
            )
            if actual.returncode != 0 or actual.stdout.strip() != target.blob_sha:
                return f"target blob mismatch: {target.path}"
        diff_bytes = self._artifacts.get_bytes(candidate.diff)
        check = subprocess.run(
            ["git", "apply", "--check", "--whitespace=error-all", "-"],
            cwd=workspace,
            input=diff_bytes,
            check=False,
            capture_output=True,
        )
        if check.returncode != 0:
            return check.stderr.decode(errors="replace").strip() or "Patch is not applicable"
        applied = subprocess.run(
            ["git", "apply", "--index", "--whitespace=error-all", "-"],
            cwd=workspace,
            input=diff_bytes,
            check=False,
            capture_output=True,
        )
        return None if applied.returncode == 0 else applied.stderr.decode(errors="replace").strip()

    def _write_regression_tests(self, workspace: Path, tests: Sequence[RegressionTest]) -> None:
        for regression in tests:
            path = (workspace / regression.path).resolve()
            if not path.is_relative_to(workspace.resolve()):
                raise ValueError("regression test escaped workspace")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(regression.content, encoding="utf-8", newline="\n")

    def _terminal_failure(
        self,
        *,
        candidate: PatchCandidate,
        baseline: BaselineResult,
        sandbox_image_digest: str,
        key: str,
        message: str,
        failure_kind: VerificationFailureKind,
        decision: VerificationDecision = VerificationDecision.FAIL,
    ) -> VerificationResult:
        output = self._artifacts.put_json(
            tenant_id=candidate.tenant_id,
            kind=ArtifactKind.TOOL_OUTPUT,
            sensitivity=Sensitivity.INTERNAL,
            value={"error": message, "failure_kind": failure_kind.value},
        )
        check = CheckResult(
            check_id="patch-apply",
            kind=CheckKind.PATCH_APPLY,
            status=(
                CheckStatus.FAILED if decision is VerificationDecision.FAIL else CheckStatus.ERROR
            ),
            duration_ms=0,
            output=output,
            failure_kind=failure_kind,
            tool=ToolInvocationRef(
                invocation_id=ToolInvocationId(
                    _stable_uuid4("tool-invocation", output.content_hash)
                ),
                tool_name="git",
                tool_version="1.0.0-phase2",
            ),
            exit_code=1,
        )
        result_ref = self._artifacts.put_json(
            tenant_id=candidate.tenant_id,
            kind=ArtifactKind.VERIFICATION,
            sensitivity=Sensitivity.INTERNAL,
            value={"candidate_id": str(candidate.candidate_id), "error": message},
        )
        result = VerificationResult(
            verification_id=VerificationId(_stable_uuid4("verification", key)),
            tenant_id=candidate.tenant_id,
            task_id=candidate.task_id,
            candidate_id=candidate.candidate_id,
            base_sha=candidate.base_sha,
            baseline=baseline.artifact,
            test_plan=baseline.test_plan_artifact,
            result=result_ref,
            sandbox_image_digest=sandbox_image_digest,
            checks=(check,),
            hard_gate_passed=False,
            decision=decision,
            failure_kind=failure_kind,
            completed_at=datetime.now(UTC),
        )
        with self._lock:
            return self._results.setdefault(key, result)

    @staticmethod
    def _baseline_key(
        task_id: TaskId, plan: TestPlan, regressions: Sequence[RegressionTest]
    ) -> str:
        payload = json.dumps(
            {
                "task": str(task_id),
                "plan": plan.model_dump(mode="json"),
                "regressions": [
                    {"path": test.path, "test_id": test.test_id, "content": test.content}
                    for test in regressions
                ],
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(payload.encode()).hexdigest()


def _read_junit(path: Path) -> Mapping[str, CheckStatus]:
    if not path.is_file():
        return {}
    root = ElementTree.parse(path).getroot()
    results: dict[str, CheckStatus] = {}
    for case in root.iter("testcase"):
        name = case.attrib.get("name", "unknown")
        test_id = name
        failed = case.find("failure") is not None or case.find("error") is not None
        skipped = case.find("skipped") is not None
        results[test_id] = (
            CheckStatus.FAILED if failed else CheckStatus.SKIPPED if skipped else CheckStatus.PASSED
        )
    return results


def _transitions(
    baseline_existing: Mapping[str, CheckStatus],
    candidate_existing: Mapping[str, CheckStatus],
    baseline_regression: Mapping[str, CheckStatus],
    candidate_regression: Mapping[str, CheckStatus],
) -> tuple[TestTransition, ...]:
    transitions: list[TestTransition] = []
    for test_id in sorted(set(baseline_existing) | set(candidate_existing)):
        transitions.append(
            TestTransition(
                test_id=test_id,
                semantic=TestSemantic.PASS_TO_PASS,
                base_status=baseline_existing.get(test_id, CheckStatus.ERROR),
                candidate_status=candidate_existing.get(test_id, CheckStatus.ERROR),
            )
        )
    for test_id in sorted(set(baseline_regression) | set(candidate_regression)):
        transitions.append(
            TestTransition(
                test_id=test_id,
                semantic=TestSemantic.FAIL_TO_PASS,
                base_status=baseline_regression.get(test_id, CheckStatus.ERROR),
                candidate_status=candidate_regression.get(test_id, CheckStatus.ERROR),
            )
        )
    return tuple(transitions)


def _static_findings(plan: TestPlan, executions: Sequence[CommandExecution]) -> int:
    for command, execution in zip(plan.commands, executions, strict=True):
        if command.kind is not CheckKind.STATIC_ANALYSIS:
            continue
        try:
            payload = json.loads(execution.stdout or "[]")
        except json.JSONDecodeError:
            return 0 if execution.exit_code == 0 else 1
        return len(payload) if isinstance(payload, list) else 1
    return 0
