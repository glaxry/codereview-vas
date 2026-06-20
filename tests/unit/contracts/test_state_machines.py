import pytest
from codereview_mas_contracts.enums import IssueStatus, PatchCandidateStatus, TaskStatus
from codereview_mas_contracts.state_machines import (
    require_issue_transition,
    require_patch_candidate_transition,
    require_task_transition,
)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (TaskStatus.QUEUED, TaskStatus.RUNNING),
        (TaskStatus.RUNNING, TaskStatus.WAITING_APPROVAL),
        (TaskStatus.WAITING_APPROVAL, TaskStatus.COMPLETED),
    ],
)
def test_allowed_task_transitions(current: TaskStatus, target: TaskStatus) -> None:
    require_task_transition(current, target)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (TaskStatus.QUEUED, TaskStatus.COMPLETED),
        (TaskStatus.COMPLETED, TaskStatus.RUNNING),
        (TaskStatus.CANCELLED, TaskStatus.RUNNING),
    ],
)
def test_forbidden_task_transitions(current: TaskStatus, target: TaskStatus) -> None:
    with pytest.raises(ValueError, match="invalid task transition"):
        require_task_transition(current, target)


def test_issue_transition_matrix_has_terminal_states() -> None:
    require_issue_transition(IssueStatus.HYPOTHESIS, IssueStatus.GROUNDED)
    require_issue_transition(IssueStatus.GROUNDED, IssueStatus.ACCEPTED)
    require_issue_transition(IssueStatus.ACCEPTED, IssueStatus.FIXED)

    with pytest.raises(ValueError, match="invalid issue transition"):
        require_issue_transition(IssueStatus.FIXED, IssueStatus.ACCEPTED)


def test_complete_task_transition_matrix() -> None:
    allowed = {
        TaskStatus.QUEUED: {TaskStatus.RUNNING, TaskStatus.CANCELLED, TaskStatus.FAILED},
        TaskStatus.RUNNING: {
            TaskStatus.WAITING_APPROVAL,
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
            TaskStatus.CANCELLED,
        },
        TaskStatus.WAITING_APPROVAL: {
            TaskStatus.RUNNING,
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
            TaskStatus.CANCELLED,
        },
        TaskStatus.COMPLETED: set(),
        TaskStatus.FAILED: set(),
        TaskStatus.CANCELLED: set(),
    }
    for current in TaskStatus:
        for target in TaskStatus:
            if target in allowed[current]:
                require_task_transition(current, target)
            else:
                with pytest.raises(ValueError, match="invalid task transition"):
                    require_task_transition(current, target)


def test_complete_issue_transition_matrix() -> None:
    allowed = {
        IssueStatus.HYPOTHESIS: {IssueStatus.GROUNDED, IssueStatus.REJECTED},
        IssueStatus.GROUNDED: {
            IssueStatus.ACCEPTED,
            IssueStatus.REJECTED,
            IssueStatus.HUMAN_REVIEW,
        },
        IssueStatus.ACCEPTED: {
            IssueStatus.FIXED,
            IssueStatus.REJECTED,
            IssueStatus.HUMAN_REVIEW,
        },
        IssueStatus.HUMAN_REVIEW: {IssueStatus.ACCEPTED, IssueStatus.REJECTED},
        IssueStatus.FIXED: set(),
        IssueStatus.REJECTED: set(),
    }
    for current in IssueStatus:
        for target in IssueStatus:
            if target in allowed[current]:
                require_issue_transition(current, target)
            else:
                with pytest.raises(ValueError, match="invalid issue transition"):
                    require_issue_transition(current, target)


def test_complete_patch_candidate_transition_matrix() -> None:
    allowed = {
        PatchCandidateStatus.PROPOSED: {
            PatchCandidateStatus.VERIFICATION_PENDING,
            PatchCandidateStatus.REJECTED,
            PatchCandidateStatus.SUPERSEDED,
        },
        PatchCandidateStatus.VERIFICATION_PENDING: {
            PatchCandidateStatus.VERIFIED,
            PatchCandidateStatus.REJECTED,
            PatchCandidateStatus.SUPERSEDED,
        },
        PatchCandidateStatus.VERIFIED: {PatchCandidateStatus.SUPERSEDED},
        PatchCandidateStatus.REJECTED: set(),
        PatchCandidateStatus.SUPERSEDED: set(),
    }
    for current in PatchCandidateStatus:
        for target in PatchCandidateStatus:
            if target in allowed[current]:
                require_patch_candidate_transition(current, target)
            else:
                with pytest.raises(ValueError, match="invalid patch candidate transition"):
                    require_patch_candidate_transition(current, target)
