from codereview_mas_contracts import VerificationDecision, VerificationFailureKind
from codereview_mas_workflow import DeterministicPatchPolicy

from tools.sample_contracts import POLICY, VERIFICATION


def test_policy_excludes_hard_gate_failures_and_replays_deterministically() -> None:
    passed = VERIFICATION
    failed = VERIFICATION.model_copy(
        update={
            "verification_id": VERIFICATION.verification_id.new(),
            "candidate_id": VERIFICATION.candidate_id.new(),
            "hard_gate_passed": False,
            "decision": VerificationDecision.FAIL,
            "failure_kind": VerificationFailureKind.TEST,
        }
    )
    policy = DeterministicPatchPolicy(policy_version="phase2-policy-1")

    first = policy.decide(
        tenant_id=POLICY.tenant_id,
        repository_id=POLICY.repository_id,
        task_id=POLICY.task_id,
        results=(failed, passed),
        changed_lines={str(failed.candidate_id): 2, str(passed.candidate_id): 3},
    )
    second = policy.decide(
        tenant_id=POLICY.tenant_id,
        repository_id=POLICY.repository_id,
        task_id=POLICY.task_id,
        results=(passed, failed),
        changed_lines={str(passed.candidate_id): 3, str(failed.candidate_id): 2},
    )

    assert first == second
    assert first.selected_candidate_id == passed.candidate_id
    rejected = next(score for score in first.candidate_scores if not score.hard_gate_passed)
    assert rejected.rank is None
    assert rejected.score_micropoints is None
