from pathlib import Path

import pytest
from codereview_mas_contracts import VerificationDecision
from codereview_mas_verification import DockerSandbox, Phase2Verifier, PythonLanguageAdapter

from tests.integration.verification.test_verifier import REGRESSION, _candidates
from tools.sample_contracts import ACCEPTED_ISSUE

pytestmark = pytest.mark.phase2


def test_candidate_runs_in_d05_docker_sandbox(tmp_path: Path) -> None:
    repository, defect_sha, store, candidates = _candidates(tmp_path)
    verifier = Phase2Verifier(
        repository=repository,
        worktree_root=tmp_path / "worktrees",
        artifact_store=store,
        sandbox=DockerSandbox(image="codereview-mas-verifier:phase2"),
    )
    plan = PythonLanguageAdapter().build_plan(base_sha=defect_sha)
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
        sandbox_image_digest="sha256:" + "7" * 64,
    )

    assert result.decision is VerificationDecision.PASS
    assert result.hard_gate_passed
    assert verifier.active_worktrees() == ()
