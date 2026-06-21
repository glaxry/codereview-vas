from pathlib import Path

from codereview_mas_artifacts import LocalArtifactStore
from codereview_mas_contracts import (
    PatchCandidate,
    VerificationDecision,
    VerificationFailureKind,
)
from codereview_mas_contracts import (
    TestCommand as Phase2TestCommand,
)
from codereview_mas_verification import (
    CommandExecution,
    LocalSandbox,
    Phase2Verifier,
    PythonLanguageAdapter,
    RegressionTest,
)
from codereview_mas_workflow import DeterministicPatchPolicy, PatchProposal, PatchSynthesisService

from tests.helpers.git_fixture import _git, create_pr_repository
from tools.sample_contracts import ACCEPTED_ISSUE, CONTEXT_PACK, MODEL_INVOCATION, POLICY

FIXTURE = Path("tests/fixtures/python_patch/repairable")
IMAGE_DIGEST = "sha256:" + "1" * 64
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


def _candidates(
    tmp_path: Path,
) -> tuple[Path, str, LocalArtifactStore, tuple[PatchCandidate, ...]]:
    repository, _, defect_sha = create_pr_repository(tmp_path / "source", FIXTURE)
    store = LocalArtifactStore(tmp_path / "artifacts")
    blob_sha = _git(repository, "rev-parse", f"{defect_sha}:src/calc.py").strip()
    service = PatchSynthesisService(store)
    candidates = service.synthesize(
        issue=ACCEPTED_ISSUE,
        context_pack=CONTEXT_PACK.model_copy(update={"base_sha": defect_sha}),
        base_sha=defect_sha,
        target_blob_hashes={"src/calc.py": blob_sha},
        proposals=tuple(
            PatchProposal(
                diff=(FIXTURE / filename).read_text(encoding="utf-8"),
                intent="Restore zero-divisor rejection.",
                hypothesis=f"{filename} restores the rejected input invariant.",
            )
            for filename in ("candidate-a.diff", "candidate-b.diff")
        ),
        generator=MODEL_INVOCATION,
        generator_version="1.0.0",
    )
    return repository, defect_sha, store, candidates


def test_baseline_then_two_candidates_have_traceable_transitions(tmp_path: Path) -> None:
    repository, defect_sha, store, candidates = _candidates(tmp_path)
    verifier = Phase2Verifier(
        repository=repository,
        worktree_root=tmp_path / "worktrees",
        artifact_store=store,
        sandbox=LocalSandbox.for_trusted_fixtures(),
    )
    plan = PythonLanguageAdapter().build_plan(base_sha=defect_sha)
    baseline = verifier.run_baseline(
        tenant_id=ACCEPTED_ISSUE.tenant_id,
        task_id=ACCEPTED_ISSUE.task_id,
        plan=plan,
        regression_tests=(REGRESSION,),
    )

    assert baseline.regression_statuses[REGRESSION.test_id].value == "failed"
    results = tuple(
        verifier.verify(
            candidate=candidate,
            baseline=baseline,
            plan=plan,
            regression_tests=(REGRESSION,),
            sandbox_image_digest=IMAGE_DIGEST,
        )
        for candidate in candidates
    )

    assert all(result.decision is VerificationDecision.PASS for result in results)
    assert all(result.coverage and result.coverage.diff_line_coverage == 1.0 for result in results)
    assert all(
        any(transition.semantic.value == "fail_to_pass" for transition in result.test_transitions)
        for result in results
    )
    assert verifier.active_worktrees() == ()

    decision = DeterministicPatchPolicy(policy_version="phase2-policy-1").decide(
        tenant_id=ACCEPTED_ISSUE.tenant_id,
        repository_id=POLICY.repository_id,
        task_id=ACCEPTED_ISSUE.task_id,
        results=results,
        changed_lines={
            str(candidate.candidate_id): candidate.changed_lines for candidate in candidates
        },
    )
    assert decision.selected_candidate_id == candidates[0].candidate_id

    repeated = verifier.verify(
        candidate=candidates[0],
        baseline=baseline,
        plan=plan,
        regression_tests=(REGRESSION,),
        sandbox_image_digest=IMAGE_DIGEST,
    )
    assert repeated == results[0]
    assert verifier.active_worktrees() == ()


def test_non_applicable_patch_is_patch_failure_not_infrastructure(tmp_path: Path) -> None:
    repository, defect_sha, store, candidates = _candidates(tmp_path)
    verifier = Phase2Verifier(
        repository=repository,
        worktree_root=tmp_path / "worktrees",
        artifact_store=store,
        sandbox=LocalSandbox.for_trusted_fixtures(),
    )
    plan = PythonLanguageAdapter().build_plan(base_sha=defect_sha)
    baseline = verifier.run_baseline(
        tenant_id=ACCEPTED_ISSUE.tenant_id,
        task_id=ACCEPTED_ISSUE.task_id,
        plan=plan,
        regression_tests=(REGRESSION,),
    )
    invalid = candidates[0].model_copy(
        update={
            "target_blobs": (
                candidates[0].target_blobs[0].model_copy(update={"blob_sha": "f" * 40}),
            )
        }
    )

    result = verifier.verify(
        candidate=invalid,
        baseline=baseline,
        plan=plan,
        regression_tests=(REGRESSION,),
        sandbox_image_digest=IMAGE_DIGEST,
    )

    assert result.decision is VerificationDecision.FAIL
    assert result.failure_kind is VerificationFailureKind.PATCH
    assert not result.hard_gate_passed
    assert verifier.active_worktrees() == ()


def test_cancellation_after_apply_is_inconclusive_and_cleans_worktree(tmp_path: Path) -> None:
    repository, defect_sha, store, candidates = _candidates(tmp_path)
    verifier = Phase2Verifier(
        repository=repository,
        worktree_root=tmp_path / "worktrees",
        artifact_store=store,
        sandbox=LocalSandbox.for_trusted_fixtures(),
    )
    plan = PythonLanguageAdapter().build_plan(base_sha=defect_sha)
    baseline = verifier.run_baseline(
        tenant_id=ACCEPTED_ISSUE.tenant_id,
        task_id=ACCEPTED_ISSUE.task_id,
        plan=plan,
        regression_tests=(REGRESSION,),
    )
    checkpoints = iter((False, True))

    result = verifier.verify(
        candidate=candidates[0],
        baseline=baseline,
        plan=plan,
        regression_tests=(REGRESSION,),
        sandbox_image_digest=IMAGE_DIGEST,
        is_cancelled=lambda: next(checkpoints),
    )

    assert result.decision is VerificationDecision.INCONCLUSIVE
    assert result.failure_kind is VerificationFailureKind.CANCELLED
    assert verifier.active_worktrees() == ()


class _BudgetSandbox:
    def execute(self, _workspace: Path, command: Phase2TestCommand) -> CommandExecution:
        return CommandExecution(
            argv=command.argv,
            exit_code=-1,
            duration_ms=command.timeout_seconds * 1000,
            stdout="",
            stderr="command timed out",
            timed_out=True,
        )


def test_timeout_is_budget_exhaustion_not_pass(tmp_path: Path) -> None:
    repository, defect_sha, store, candidates = _candidates(tmp_path)
    plan = PythonLanguageAdapter().build_plan(base_sha=defect_sha)
    baseline_verifier = Phase2Verifier(
        repository=repository,
        worktree_root=tmp_path / "baseline-worktrees",
        artifact_store=store,
        sandbox=LocalSandbox.for_trusted_fixtures(),
    )
    baseline = baseline_verifier.run_baseline(
        tenant_id=ACCEPTED_ISSUE.tenant_id,
        task_id=ACCEPTED_ISSUE.task_id,
        plan=plan,
        regression_tests=(REGRESSION,),
    )
    verifier = Phase2Verifier(
        repository=repository,
        worktree_root=tmp_path / "candidate-worktrees",
        artifact_store=store,
        sandbox=_BudgetSandbox(),
    )

    result = verifier.verify(
        candidate=candidates[0],
        baseline=baseline,
        plan=plan,
        regression_tests=(REGRESSION,),
        sandbox_image_digest=IMAGE_DIGEST,
    )

    assert result.decision is VerificationDecision.BUDGET_EXHAUSTED
    assert result.failure_kind is VerificationFailureKind.BUDGET
    assert not result.hard_gate_passed
    assert verifier.active_worktrees() == ()


def test_pre_existing_failure_is_preserved_not_attributed_to_patch(tmp_path: Path) -> None:
    repository, _, store, _ = _candidates(tmp_path)
    failing_test = repository / "tests" / "test_preexisting.py"
    failing_test.write_text(
        "def test_preexisting_failure() -> None:\n    assert False, 'known baseline failure'\n",
        encoding="utf-8",
        newline="\n",
    )
    _git(repository, "add", "tests/test_preexisting.py")
    _git(repository, "commit", "-m", "known failing baseline")
    base_sha = _git(repository, "rev-parse", "HEAD").strip()
    blob_sha = _git(repository, "rev-parse", f"{base_sha}:src/calc.py").strip()
    candidates = PatchSynthesisService(store).synthesize(
        issue=ACCEPTED_ISSUE,
        context_pack=CONTEXT_PACK.model_copy(update={"base_sha": base_sha}),
        base_sha=base_sha,
        target_blob_hashes={"src/calc.py": blob_sha},
        proposals=tuple(
            PatchProposal(
                diff=(FIXTURE / filename).read_text(encoding="utf-8"),
                intent="Restore zero-divisor rejection.",
                hypothesis=f"{filename} restores the rejected input invariant.",
            )
            for filename in ("candidate-a.diff", "candidate-b.diff")
        ),
        generator=MODEL_INVOCATION,
        generator_version="1.0.0",
    )
    verifier = Phase2Verifier(
        repository=repository,
        worktree_root=tmp_path / "worktrees",
        artifact_store=store,
        sandbox=LocalSandbox.for_trusted_fixtures(),
    )
    plan = PythonLanguageAdapter().build_plan(base_sha=base_sha)
    baseline = verifier.run_baseline(
        tenant_id=ACCEPTED_ISSUE.tenant_id,
        task_id=ACCEPTED_ISSUE.task_id,
        plan=plan,
        regression_tests=(REGRESSION,),
    )
    result = verifier.verify(
        candidate=candidates[0],
        baseline=baseline,
        plan=plan,
        regression_tests=(REGRESSION,),
        sandbox_image_digest=IMAGE_DIGEST,
    )

    assert baseline.existing_statuses["test_preexisting_failure"].value == "failed"
    transition = next(
        item for item in result.test_transitions if item.test_id == "test_preexisting_failure"
    )
    assert transition.base_status.value == "failed"
    assert transition.candidate_status.value == "failed"
    assert result.static_analysis and result.static_analysis.new_findings == 0
    assert result.decision is VerificationDecision.PASS
