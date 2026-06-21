"""Executable Phase 1 Worker permission and retry policies."""

from codereview_mas_contracts.enums import (
    NetworkAccess,
    RepositoryAccess,
    WorkerErrorCode,
    WorkerKind,
)
from codereview_mas_contracts.worker_messages import RetryRule, WorkerExecutionPolicy


def phase1_worker_policies() -> tuple[WorkerExecutionPolicy, ...]:
    transient = RetryRule(
        error_code=WorkerErrorCode.TOOL_FAILURE,
        retryable=True,
        max_attempts=2,
        initial_backoff_seconds=1,
        max_backoff_seconds=10,
    )
    invalid = RetryRule(
        error_code=WorkerErrorCode.INVALID_INPUT,
        retryable=False,
        max_attempts=1,
        initial_backoff_seconds=0,
        max_backoff_seconds=0,
    )
    denied = RetryRule(
        error_code=WorkerErrorCode.POLICY_DENIED,
        retryable=False,
        max_attempts=1,
        initial_backoff_seconds=0,
        max_backoff_seconds=0,
    )
    return (
        WorkerExecutionPolicy(
            worker=WorkerKind.CHANGE_INTELLIGENCE,
            repository_access=RepositoryAccess.READ_ONLY,
            workspace_write=False,
            network_access=NetworkAccess.DENY,
            model_access=False,
            execute_repository_code=False,
            write_long_term_memory=False,
            allowed_tools=("git", "python-ast", "tree-sitter-python"),
            call_timeout_seconds=120,
            heartbeat_timeout_seconds=30,
            max_attempts=2,
            retry_rules=(transient, invalid, denied),
        ),
        WorkerExecutionPolicy(
            worker=WorkerKind.REVIEW,
            repository_access=RepositoryAccess.ARTIFACT_ONLY,
            workspace_write=False,
            network_access=NetworkAccess.ALLOWLIST,
            allowed_network_hosts=("model-gateway.internal",),
            model_access=True,
            execute_repository_code=False,
            write_long_term_memory=False,
            allowed_tools=("model-gateway",),
            call_timeout_seconds=120,
            heartbeat_timeout_seconds=30,
            max_attempts=2,
            retry_rules=(transient, invalid, denied),
        ),
        WorkerExecutionPolicy(
            worker=WorkerKind.ISSUE_JUDGE,
            repository_access=RepositoryAccess.ARTIFACT_ONLY,
            workspace_write=False,
            network_access=NetworkAccess.DENY,
            model_access=False,
            execute_repository_code=False,
            write_long_term_memory=False,
            allowed_tools=("artifact-reader",),
            call_timeout_seconds=60,
            heartbeat_timeout_seconds=30,
            max_attempts=1,
            retry_rules=(invalid, denied),
        ),
        WorkerExecutionPolicy(
            worker=WorkerKind.REPORT,
            repository_access=RepositoryAccess.ARTIFACT_ONLY,
            workspace_write=False,
            network_access=NetworkAccess.DENY,
            model_access=False,
            execute_repository_code=False,
            write_long_term_memory=False,
            allowed_tools=("artifact-reader", "artifact-writer"),
            call_timeout_seconds=60,
            heartbeat_timeout_seconds=30,
            max_attempts=1,
            retry_rules=(invalid, denied),
        ),
        WorkerExecutionPolicy(
            worker=WorkerKind.PATCH_SYNTHESIS,
            repository_access=RepositoryAccess.ARTIFACT_ONLY,
            workspace_write=False,
            network_access=NetworkAccess.DENY,
            model_access=False,
            execute_repository_code=False,
            write_long_term_memory=False,
            allowed_tools=("artifact-reader",),
            call_timeout_seconds=30,
            heartbeat_timeout_seconds=15,
            max_attempts=1,
            retry_rules=(invalid, denied),
        ),
        WorkerExecutionPolicy(
            worker=WorkerKind.VERIFICATION,
            repository_access=RepositoryAccess.ARTIFACT_ONLY,
            workspace_write=False,
            network_access=NetworkAccess.DENY,
            model_access=False,
            execute_repository_code=False,
            write_long_term_memory=False,
            allowed_tools=("artifact-reader",),
            call_timeout_seconds=30,
            heartbeat_timeout_seconds=15,
            max_attempts=1,
            retry_rules=(invalid, denied),
        ),
    )


def phase2_worker_policies() -> tuple[WorkerExecutionPolicy, ...]:
    """Enable only the two Phase 2 capabilities at their separate trust boundaries."""

    policies = {policy.worker: policy for policy in phase1_worker_policies()}
    transient = RetryRule(
        error_code=WorkerErrorCode.TOOL_FAILURE,
        retryable=True,
        max_attempts=2,
        initial_backoff_seconds=1,
        max_backoff_seconds=10,
    )
    exhausted = RetryRule(
        error_code=WorkerErrorCode.RESOURCE_EXHAUSTED,
        retryable=False,
        max_attempts=1,
        initial_backoff_seconds=0,
        max_backoff_seconds=0,
    )
    cancelled = RetryRule(
        error_code=WorkerErrorCode.CANCELLED,
        retryable=False,
        max_attempts=1,
        initial_backoff_seconds=0,
        max_backoff_seconds=0,
    )
    policies[WorkerKind.PATCH_SYNTHESIS] = WorkerExecutionPolicy(
        worker=WorkerKind.PATCH_SYNTHESIS,
        repository_access=RepositoryAccess.ARTIFACT_ONLY,
        workspace_write=False,
        network_access=NetworkAccess.ALLOWLIST,
        allowed_network_hosts=("model-gateway.internal",),
        model_access=True,
        execute_repository_code=False,
        write_long_term_memory=False,
        allowed_tools=("artifact-reader", "artifact-writer", "model-gateway"),
        call_timeout_seconds=180,
        heartbeat_timeout_seconds=30,
        max_attempts=2,
        retry_rules=(transient, exhausted, cancelled),
    )
    policies[WorkerKind.VERIFICATION] = WorkerExecutionPolicy(
        worker=WorkerKind.VERIFICATION,
        repository_access=RepositoryAccess.READ_ONLY,
        workspace_write=True,
        network_access=NetworkAccess.DENY,
        model_access=False,
        execute_repository_code=True,
        write_long_term_memory=False,
        allowed_tools=("git", "python", "pytest", "coverage", "ruff"),
        call_timeout_seconds=900,
        heartbeat_timeout_seconds=30,
        max_attempts=2,
        retry_rules=(transient, exhausted, cancelled),
    )
    return tuple(policies[kind] for kind in WorkerKind)
