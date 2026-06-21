"""Phase 2 public contract invariants."""

from pathlib import Path

import pytest
from codereview_mas_contracts import (
    CheckKind,
    CheckStatus,
    PolicyDecisionKind,
    VerificationDecision,
    VerificationFailureKind,
    WorkerErrorCode,
    WorkerExecutionPolicy,
    WorkerKind,
)
from codereview_mas_contracts import (
    TestCommand as Phase2TestCommand,
)
from codereview_mas_contracts import (
    TestSemantic as Phase2TestSemantic,
)
from codereview_mas_contracts.enums import NetworkAccess, RepositoryAccess
from codereview_mas_contracts.worker_messages import RetryRule
from pydantic import ValidationError


def test_test_command_is_argv_not_a_shell_string() -> None:
    command = Phase2TestCommand(
        command_id="existing-tests",
        kind=CheckKind.EXISTING_TESTS,
        argv=("python", "-m", "pytest", "-q"),
        working_directory=".",
        timeout_seconds=120,
        semantic=Phase2TestSemantic.PASS_TO_PASS,
    )

    assert command.argv[0] == "python"
    with pytest.raises(ValidationError):
        Phase2TestCommand(
            command_id="bad",
            kind=CheckKind.EXISTING_TESTS,
            argv=("python -m pytest; curl example.invalid",),
            working_directory=".",
            timeout_seconds=120,
            semantic=Phase2TestSemantic.PASS_TO_PASS,
        )


def test_test_command_rejects_workspace_escape() -> None:
    with pytest.raises(ValidationError):
        Phase2TestCommand(
            command_id="escape",
            kind=CheckKind.BUILD,
            argv=("python", "-m", "compileall", "src"),
            working_directory="../outside",
            timeout_seconds=30,
        )


def test_only_verification_worker_may_execute_repository_code() -> None:
    policy = WorkerExecutionPolicy(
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
        retry_rules=(
            RetryRule(
                error_code=WorkerErrorCode.TOOL_FAILURE,
                retryable=True,
                max_attempts=2,
                initial_backoff_seconds=1,
                max_backoff_seconds=10,
            ),
        ),
    )
    assert policy.execute_repository_code

    with pytest.raises(ValidationError):
        WorkerExecutionPolicy.model_validate(
            policy.model_copy(
                update={"worker": WorkerKind.PATCH_SYNTHESIS, "model_access": True}
            ).model_dump(mode="python")
        )


def test_phase2_enums_distinguish_inconclusive_and_failure_domains() -> None:
    assert VerificationDecision.INCONCLUSIVE.value == "inconclusive"
    assert {
        VerificationFailureKind.INFRASTRUCTURE,
        VerificationFailureKind.TEST,
        VerificationFailureKind.PATCH,
        VerificationFailureKind.BUDGET,
        VerificationFailureKind.CANCELLED,
    }
    assert PolicyDecisionKind.DENY.value == "deny"
    assert CheckStatus.ERROR.value == "error"


def test_phase2_adr_exists() -> None:
    assert Path("docs/decisions/0004-phase2-patch-verification-boundary.md").is_file()
