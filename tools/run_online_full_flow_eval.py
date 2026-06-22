"""Explicit paid full-flow evaluation across every model-eligible workflow stage."""

import argparse
import difflib
import hashlib
import json
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from codereview_mas_artifacts import LocalArtifactStore
from codereview_mas_code_intelligence import (
    AnalysisLimits,
    SafeGitRepository,
    analyze_python_changes,
)
from codereview_mas_contracts import (
    ArtifactKind,
    Budget,
    CheckStatus,
    CodeLocation,
    ContextBudget,
    ContextItem,
    ContextPack,
    ContextPackId,
    EpisodicCase,
    HypothesisId,
    IssueStatus,
    MemoryId,
    MemoryLifecycleState,
    MemorySourceKind,
    MemoryVerification,
    MemoryVerificationMethod,
    MemoryVerificationStatus,
    RepositoryId,
    ReviewHypothesis,
    ReviewHypothesisBatch,
    Sensitivity,
    TaskId,
    TenantId,
    TestSemantic,
    ValidityRange,
    VerificationDecision,
)
from codereview_mas_contracts.phase1 import HypothesisEvidenceClaim
from codereview_mas_memory import MemoryCurator
from codereview_mas_model_gateway import (
    DeepSeekProvider,
    ModelGateway,
    ModelProfile,
    load_prompt_manifest,
)
from codereview_mas_verification import (
    DockerSandbox,
    Phase2Verifier,
    PythonLanguageAdapter,
    RegressionTest,
)
from codereview_mas_workflow import (
    DeterministicPatchPolicy,
    PatchProposal,
    PatchSynthesisService,
    judge_hypotheses,
)

from evals.full_flow import (
    FullFlowCandidateResult,
    FullFlowInvocation,
    FullFlowReport,
    OnlinePatchInput,
    OnlinePatchOutput,
    load_full_flow_manifest,
)
from evals.online import OnlineReviewInput, OnlineReviewOutput
from tests.helpers.git_fixture import _git, create_pr_repository
from tools.run_online_model_eval import _load_secret

ROOT = Path(__file__).resolve().parents[1]
REGRESSION = RegressionTest(
    path=".codereview_generated_tests/test_zero_divisor.py",
    test_id="test_zero_divisor_is_rejected",
    content=(
        "from src.calc import divide\n\n"
        "def test_zero_divisor_is_rejected() -> None:\n"
        "    try:\n"
        "        divide(1, 0)\n"
        "    except ValueError:\n"
        "        return\n"
        "    raise AssertionError('zero divisor was accepted')\n"
    ),
)


def _stable_uuid(value: str) -> UUID:
    return UUID(bytes=hashlib.sha256(value.encode()).digest()[:16], version=4)


def _safe_repo_path(relative: str) -> Path:
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError("full-flow fixture escapes repository")
    return path


def _canonical_diff(path: str, before: str, after: str) -> str:
    before_lines = (before.rstrip("\r\n") + "\n").splitlines(keepends=True)
    after_lines = (after.rstrip("\r\n") + "\n").splitlines(keepends=True)
    if before_lines == after_lines:
        raise ValueError("model Patch proposal does not change the target source")
    body = "".join(
        difflib.unified_diff(
            before_lines,
            after_lines,
            fromfile=f"a/{path}",
            tofile=f"b/{path}",
            n=3,
        )
    )
    if not body.endswith("\n"):
        body += "\n"
    return f"diff --git a/{path} b/{path}\n{body}"


def _image_digest(image: str) -> str:
    result = subprocess.run(
        ["docker", "image", "inspect", "--format={{.Id}}", image],
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    digest = result.stdout.strip()
    if result.returncode != 0 or not digest.startswith("sha256:") or len(digest) != 71:
        raise RuntimeError("the declared verifier image is unavailable")
    return digest


def _invocation(stage: str, result: object) -> FullFlowInvocation:
    from codereview_mas_model_gateway import InvocationResult

    typed = result
    if not isinstance(typed, InvocationResult):
        raise TypeError("unexpected model invocation result")
    metadata = typed.metadata
    return FullFlowInvocation(
        stage=stage,
        prompt_id=metadata.invocation.prompt_id,
        prompt_version=metadata.invocation.prompt_version,
        input_hash=metadata.input_hash,
        output_hash=metadata.output_hash,
        input_tokens=metadata.input_tokens,
        output_tokens=metadata.output_tokens,
        cost_microusd=metadata.cost_microusd,
        latency_ms=metadata.latency_ms,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--manifest",
        type=Path,
        default=ROOT / "evals/manifests/deepseek-full-flow-v1.yaml",
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    manifest_path = args.manifest.resolve()
    if not manifest_path.is_relative_to(ROOT):
        raise ValueError("full-flow manifest must stay inside the repository")
    manifest = load_full_flow_manifest(manifest_path)
    fixture_root = _safe_repo_path(manifest.fixture_root)
    provider = DeepSeekProvider(api_key=_load_secret("DEEPSEEK_API_KEY"))
    profile = ModelProfile(
        profile_id=manifest.model_profile,
        provider=manifest.provider,
        model_name=manifest.model_name,
        capabilities=("structured_output", "json_output"),
        max_input_tokens=128_000,
        max_output_tokens=manifest.max_output_tokens,
        cost_per_input_token_microusd=0,
        cost_per_output_token_microusd=0,
    )
    gateway = ModelGateway(
        profiles={manifest.model_profile: profile},
        provider=provider,
        repository_root=ROOT,
    )
    prompt_manifest = load_prompt_manifest(ROOT / "prompts/manifest.yaml")
    review_prompt = prompt_manifest.resolve(
        manifest.review_prompt_id, manifest.review_prompt_version
    )
    patch_prompt = prompt_manifest.resolve(manifest.patch_prompt_id, manifest.patch_prompt_version)
    budget = Budget(
        max_model_tokens=manifest.max_model_tokens_per_call,
        max_tool_calls=0,
        max_cost_microusd=manifest.max_cost_microusd_per_call,
        timeout_seconds=180,
    )
    tenant_id = TenantId(_stable_uuid("online-full-flow:tenant"))
    task_id = TaskId(_stable_uuid("online-full-flow:task"))
    repository_id = RepositoryId(_stable_uuid("online-full-flow:repository"))

    with tempfile.TemporaryDirectory(prefix="codereview-online-full-flow-") as temporary:
        run_root = Path(temporary)
        repository, base_sha, head_sha = create_pr_repository(run_root / "source", fixture_root)
        safe_repository = SafeGitRepository(repository, allowed_roots=(run_root,))
        analysis = analyze_python_changes(
            safe_repository,
            tenant_id=tenant_id,
            task_id=task_id,
            repository_id=repository_id,
            base_ref=base_sha,
            head_ref=head_sha,
            limits=AnalysisLimits(max_files=8, max_symbols=32, max_context_bytes=32_000),
        )
        if len(analysis.change_set.files) != 1 or not analysis.sources:
            raise RuntimeError("synthetic fixture did not produce one bounded changed source")
        changed_file = analysis.change_set.files[0]
        if not changed_file.hunks:
            raise RuntimeError("synthetic fixture did not produce a changed hunk")
        changed_hunk = changed_file.hunks[0]
        store = LocalArtifactStore(run_root / "artifacts")
        change_set_ref = store.put_json(
            tenant_id=tenant_id,
            kind=ArtifactKind.TOOL_OUTPUT,
            sensitivity=Sensitivity.CONFIDENTIAL,
            value=analysis.change_set.model_dump(mode="json"),
        )
        context_items: list[ContextItem] = []
        for source in analysis.sources:
            source_ref = store.put_bytes(
                tenant_id=tenant_id,
                kind=ArtifactKind.CODE_SNAPSHOT,
                media_type="text/x-python",
                sensitivity=Sensitivity.CONFIDENTIAL,
                content=source.content,
            )
            context_items.append(
                ContextItem(
                    artifact=source_ref,
                    path=source.path,
                    line_start=source.line_start,
                    line_end=source.line_end,
                    symbol=source.symbol,
                    relation=source.relation,
                    retrieval_score=source.score,
                    trust=source.trust,
                )
            )
        used_bytes = sum(len(source.content) for source in analysis.sources)
        context_pack = ContextPack(
            context_pack_id=ContextPackId(_stable_uuid("online-full-flow:context")),
            tenant_id=tenant_id,
            task_id=task_id,
            repository_id=repository_id,
            base_sha=analysis.change_set.base_sha,
            head_sha=analysis.change_set.head_sha,
            task="review-python-changes",
            items=tuple(context_items),
            budget=ContextBudget(
                max_items=32,
                max_symbols=32,
                max_graph_depth=2,
                max_bytes=32_000,
                max_estimated_tokens=8_000,
                used_bytes=used_bytes,
                used_estimated_tokens=max(1, used_bytes // 4),
                truncated=False,
            ),
            change_set_artifact=change_set_ref,
        )
        base_code = safe_repository.read_file(
            base_sha, changed_file.path, max_bytes=32_000
        ).decode()
        head_code = safe_repository.read_file(
            head_sha, changed_file.path, max_bytes=32_000
        ).decode()
        review_result = gateway.invoke_structured(
            profile_id=manifest.model_profile,
            prompt=review_prompt,
            input_value=OnlineReviewInput(
                case_id="live-case-001",
                task="Review the introduced zero-divisor behavior change.",
                path=changed_file.path,
                base_code=base_code,
                head_code=head_code,
                changed_line_start=changed_hunk.new_start,
                changed_line_end=changed_hunk.new_start + changed_hunk.new_lines - 1,
            ),
            output_model=OnlineReviewOutput,
            budget=budget,
        )
        if len(review_result.output.findings) != 1:
            raise RuntimeError("real review model must produce exactly one grounded finding")
        finding = review_result.output.findings[0]
        source_item = next(item for item in context_items if item.path == finding.path)
        hypothesis = ReviewHypothesis(
            hypothesis_id=HypothesisId(_stable_uuid("online-full-flow:hypothesis")),
            tenant_id=tenant_id,
            task_id=task_id,
            category=finding.category,
            severity=finding.severity,
            confidence=finding.confidence,
            title=finding.title,
            claim=finding.claim,
            impact=finding.impact,
            affected_symbols=tuple(
                item.symbol for item in context_items if item.symbol is not None
            ),
            evidence_claims=(
                HypothesisEvidenceClaim(
                    location=CodeLocation(
                        path=finding.path,
                        start_line=finding.line,
                        end_line=finding.line,
                        content_hash=source_item.artifact.content_hash,
                    ),
                    observation=finding.claim,
                    expected_behavior="A zero divisor must be rejected with ValueError.",
                ),
            ),
            model_invocation=review_result.metadata.invocation,
        )
        judgements = judge_hypotheses(
            hypotheses=ReviewHypothesisBatch(hypotheses=(hypothesis,)),
            context_pack=context_pack,
            change_set=analysis.change_set,
        )
        accepted = tuple(
            judgement.issue
            for judgement in judgements.judgements
            if judgement.issue is not None and judgement.decision.value == "accepted"
        )
        if len(accepted) != 1:
            raise RuntimeError("deterministic Issue Judge did not accept the grounded finding")
        issue = accepted[0]
        target_blob = _git(repository, "rev-parse", f"{head_sha}:{changed_file.path}").strip()
        patch_result = gateway.invoke_structured(
            profile_id=manifest.model_profile,
            prompt=patch_prompt,
            input_value=OnlinePatchInput(
                accepted_issue_title=issue.title,
                accepted_issue_claim=issue.claim,
                accepted_issue_impact=issue.impact,
                path=changed_file.path,
                line=issue.location.start_line,
                base_sha=head_sha,
                target_blob_hash=target_blob,
                source_code=head_code,
                candidate_count=manifest.candidate_count,
                max_changed_files=1,
                max_changed_lines=20,
            ),
            output_model=OnlinePatchOutput,
            budget=budget,
        )
        proposals = tuple(
            PatchProposal(
                diff=_canonical_diff(changed_file.path, head_code, proposal.replacement_source),
                intent=proposal.intent,
                hypothesis=proposal.hypothesis,
                assumptions=proposal.assumptions,
                risk_flags=proposal.risk_flags,
            )
            for proposal in patch_result.output.proposals
        )
        candidates = PatchSynthesisService(store).synthesize(
            issue=issue,
            context_pack=context_pack.model_copy(update={"base_sha": head_sha}),
            base_sha=head_sha,
            target_blob_hashes={changed_file.path: target_blob},
            proposals=proposals,
            generator=patch_result.metadata.invocation,
            generator_version="1.0.0",
        )
        image_digest = _image_digest(manifest.verifier_image)
        verifier = Phase2Verifier(
            repository=repository,
            worktree_root=run_root / "worktrees",
            artifact_store=store,
            sandbox=DockerSandbox(image=manifest.verifier_image),
        )
        plan = PythonLanguageAdapter().build_plan(base_sha=head_sha)
        baseline = verifier.run_baseline(
            tenant_id=tenant_id,
            task_id=task_id,
            plan=plan,
            regression_tests=(REGRESSION,),
        )
        baseline_status = baseline.regression_statuses[REGRESSION.test_id]
        if baseline_status is not CheckStatus.FAILED:
            raise RuntimeError("baseline must fail the trusted regression test")
        verification_results = tuple(
            verifier.verify(
                candidate=candidate,
                baseline=baseline,
                plan=plan,
                regression_tests=(REGRESSION,),
                sandbox_image_digest=image_digest,
            )
            for candidate in candidates
        )
        decision = DeterministicPatchPolicy(policy_version="phase2-policy-1").decide(
            tenant_id=tenant_id,
            repository_id=repository_id,
            task_id=task_id,
            results=verification_results,
            changed_lines={
                str(candidate.candidate_id): candidate.changed_lines for candidate in candidates
            },
        )
        if decision.selected_candidate_id is None:
            diagnostics = [
                {
                    "candidate_hash": candidate.diff.content_hash,
                    "decision": verification.decision.value,
                    "failure_kind": (
                        verification.failure_kind.value
                        if verification.failure_kind is not None
                        else None
                    ),
                    "checks": [
                        {
                            "kind": check.kind.value,
                            "status": check.status.value,
                            "failure_kind": (
                                check.failure_kind.value if check.failure_kind is not None else None
                            ),
                        }
                        for check in verification.checks
                    ],
                    "transitions": [
                        {
                            "semantic": transition.semantic.value,
                            "base": transition.base_status.value,
                            "candidate": transition.candidate_status.value,
                        }
                        for transition in verification.test_transitions
                    ],
                }
                for candidate, verification in zip(candidates, verification_results, strict=True)
            ]
            print(json.dumps({"candidate_diagnostics": diagnostics}, indent=2), flush=True)
            raise RuntimeError("no real-model candidate passed deterministic hard gates")
        selected_index = next(
            index
            for index, candidate in enumerate(candidates)
            if candidate.candidate_id == decision.selected_candidate_id
        )
        selected_candidate = candidates[selected_index]
        selected_verification = verification_results[selected_index]
        selected_fail_to_pass = any(
            transition.semantic is TestSemantic.FAIL_TO_PASS
            and transition.base_status is CheckStatus.FAILED
            and transition.candidate_status is CheckStatus.PASSED
            for transition in selected_verification.test_transitions
        )
        selected_pass_to_pass = any(
            transition.semantic is TestSemantic.PASS_TO_PASS
            and transition.base_status is CheckStatus.PASSED
            and transition.candidate_status is CheckStatus.PASSED
            for transition in selected_verification.test_transitions
        )
        if (
            selected_verification.decision is not VerificationDecision.PASS
            or not selected_verification.hard_gate_passed
            or not selected_fail_to_pass
            or not selected_pass_to_pass
            or selected_verification.coverage is None
            or selected_verification.coverage.diff_line_coverage < 1.0
            or verifier.active_worktrees()
        ):
            raise RuntimeError("selected candidate lacks required deterministic tool evidence")
        verification_ref = store.put_json(
            tenant_id=tenant_id,
            kind=ArtifactKind.VERIFICATION,
            sensitivity=Sensitivity.INTERNAL,
            value=selected_verification.model_dump(mode="json"),
        )
        memory = EpisodicCase(
            memory_id=MemoryId(_stable_uuid("online-full-flow:memory")),
            tenant_id=tenant_id,
            repository_id=repository_id,
            task_id=task_id,
            issue_id=issue.issue_id,
            verification_id=selected_verification.verification_id,
            validity=ValidityRange(branch_scope="main", valid_from_commit=head_sha),
            subject_fingerprints=(f"path:{changed_file.path}",),
            statement="A fail-to-pass tool run verified a repair for zero-divisor rejection.",
            source_artifacts=(issue.evidence[0].artifact, verification_ref),
            verification=MemoryVerification(
                status=MemoryVerificationStatus.VERIFIED,
                method=MemoryVerificationMethod.FAIL_TO_PASS,
                source_kind=MemorySourceKind.FAIL_TO_PASS_CASE,
                verifier_identity="phase2-verifier-1.0.0",
                verified_at=datetime.now(UTC),
                evidence_artifacts=(verification_ref,),
            ),
            confidence=1.0,
            freshness=MemoryLifecycleState.CURRENT,
            created_by="memory-curator-1.0.0",
            created_at=datetime.now(UTC),
        )
        memory_result = MemoryCurator().write(
            memory,
            tenant_id=tenant_id,
            repository_id=repository_id,
            issue_status=IssueStatus.ACCEPTED,
        )
        candidate_results: list[FullFlowCandidateResult] = []
        for candidate, verification in zip(candidates, verification_results, strict=True):
            fail_to_pass = any(
                transition.semantic is TestSemantic.FAIL_TO_PASS
                and transition.base_status is CheckStatus.FAILED
                and transition.candidate_status is CheckStatus.PASSED
                for transition in verification.test_transitions
            )
            pass_to_pass = any(
                transition.semantic is TestSemantic.PASS_TO_PASS
                and transition.base_status is CheckStatus.PASSED
                and transition.candidate_status is CheckStatus.PASSED
                for transition in verification.test_transitions
            )
            candidate_results.append(
                FullFlowCandidateResult(
                    candidate_hash=candidate.diff.content_hash,
                    decision=verification.decision,
                    hard_gate_passed=verification.hard_gate_passed,
                    fail_to_pass=fail_to_pass,
                    pass_to_pass=pass_to_pass,
                    diff_line_coverage=(
                        verification.coverage.diff_line_coverage
                        if verification.coverage is not None
                        else 0.0
                    ),
                    worktree_cleaned=verifier.active_worktrees() == (),
                )
            )
        invocations = (
            _invocation("review", review_result),
            _invocation("patch_synthesis", patch_result),
        )
        report = FullFlowReport(
            suite_id=manifest.suite_id,
            suite_version=manifest.version,
            evaluator_version=manifest.evaluator_version,
            generated_at=datetime.now(UTC),
            dataset_source_license=manifest.dataset_source_license,
            provider=manifest.provider,
            model_name=manifest.model_name,
            model_profile=manifest.model_profile,
            pricing_date=provider.pricing.price_date,
            external_model_calls=True,
            raw_content_retained=False,
            change_intelligence_completed=True,
            grounded_issue_count=len(accepted),
            candidate_count=len(candidates),
            baseline_regression_status=baseline_status,
            selected_candidate_hash=selected_candidate.diff.content_hash,
            verified_memory_written=not memory_result.duplicate,
            invocations=invocations,
            candidates=tuple(candidate_results),
            total_input_tokens=sum(item.input_tokens for item in invocations),
            total_output_tokens=sum(item.output_tokens for item in invocations),
            total_cost_microusd=sum(item.cost_microusd for item in invocations),
            total_model_latency_ms=sum(item.latency_ms for item in invocations),
        )

    output = args.output
    if output is None:
        timestamp = report.generated_at.strftime("%Y%m%dT%H%M%SZ")
        output = ROOT / manifest.report_directory / f"deepseek-full-flow-{timestamp}.json"
    output = output.resolve()
    generated_root = (ROOT / "evals/reports/generated").resolve()
    if not output.is_relative_to(generated_root):
        raise ValueError("full-flow reports must stay in the ignored generated directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(report.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"
    output.write_text(rendered, encoding="utf-8", newline="\n")
    print(rendered, end="")
    print(f"online full-flow report: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
