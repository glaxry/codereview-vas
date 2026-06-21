from codereview_mas_contracts.enums import (
    NetworkAccess,
    RepositoryAccess,
    WorkerErrorCode,
    WorkerKind,
)
from codereview_mas_workflow import phase1_worker_policies, phase2_worker_policies


def test_every_phase1_worker_has_closed_permissions_and_retry_rules() -> None:
    policies = phase1_worker_policies()

    assert {policy.worker for policy in policies} == set(WorkerKind)
    assert all(policy.execute_repository_code is False for policy in policies)
    assert all(policy.retry_rules for policy in policies)
    assert all(
        any(rule.error_code is WorkerErrorCode.INVALID_INPUT for rule in policy.retry_rules)
        for policy in policies
    )
    change = next(policy for policy in policies if policy.worker is WorkerKind.CHANGE_INTELLIGENCE)
    assert change.repository_access is RepositoryAccess.READ_ONLY
    assert change.network_access is NetworkAccess.DENY


def test_only_review_worker_has_model_and_allowlisted_network_access() -> None:
    policies = phase1_worker_policies()
    model_workers = {policy.worker for policy in policies if policy.model_access}
    network_workers = {
        policy.worker for policy in policies if policy.network_access is NetworkAccess.ALLOWLIST
    }

    assert model_workers == {WorkerKind.REVIEW}
    assert network_workers == {WorkerKind.REVIEW}


def test_phase2_patch_and_verification_permissions_are_separated() -> None:
    policies = {policy.worker: policy for policy in phase2_worker_policies()}
    patch = policies[WorkerKind.PATCH_SYNTHESIS]
    verification = policies[WorkerKind.VERIFICATION]

    assert patch.model_access
    assert not patch.execute_repository_code
    assert not patch.workspace_write
    assert verification.execute_repository_code
    assert verification.workspace_write
    assert not verification.model_access
    assert verification.network_access is NetworkAccess.DENY
    assert set(verification.allowed_tools) == {"git", "python", "pytest", "coverage", "ruff"}
