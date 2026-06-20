"""Explicit deterministic state-transition rules."""

from .enums import IssueStatus, PatchCandidateStatus, TaskStatus

_TASK_TRANSITIONS: dict[TaskStatus, frozenset[TaskStatus]] = {
    TaskStatus.QUEUED: frozenset({TaskStatus.RUNNING, TaskStatus.CANCELLED, TaskStatus.FAILED}),
    TaskStatus.RUNNING: frozenset(
        {
            TaskStatus.WAITING_APPROVAL,
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
            TaskStatus.CANCELLED,
        }
    ),
    TaskStatus.WAITING_APPROVAL: frozenset(
        {TaskStatus.RUNNING, TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED}
    ),
    TaskStatus.COMPLETED: frozenset(),
    TaskStatus.FAILED: frozenset(),
    TaskStatus.CANCELLED: frozenset(),
}

_ISSUE_TRANSITIONS: dict[IssueStatus, frozenset[IssueStatus]] = {
    IssueStatus.HYPOTHESIS: frozenset({IssueStatus.GROUNDED, IssueStatus.REJECTED}),
    IssueStatus.GROUNDED: frozenset(
        {IssueStatus.ACCEPTED, IssueStatus.REJECTED, IssueStatus.HUMAN_REVIEW}
    ),
    IssueStatus.ACCEPTED: frozenset(
        {IssueStatus.FIXED, IssueStatus.REJECTED, IssueStatus.HUMAN_REVIEW}
    ),
    IssueStatus.HUMAN_REVIEW: frozenset({IssueStatus.ACCEPTED, IssueStatus.REJECTED}),
    IssueStatus.FIXED: frozenset(),
    IssueStatus.REJECTED: frozenset(),
}

_PATCH_TRANSITIONS: dict[PatchCandidateStatus, frozenset[PatchCandidateStatus]] = {
    PatchCandidateStatus.PROPOSED: frozenset(
        {
            PatchCandidateStatus.VERIFICATION_PENDING,
            PatchCandidateStatus.REJECTED,
            PatchCandidateStatus.SUPERSEDED,
        }
    ),
    PatchCandidateStatus.VERIFICATION_PENDING: frozenset(
        {
            PatchCandidateStatus.VERIFIED,
            PatchCandidateStatus.REJECTED,
            PatchCandidateStatus.SUPERSEDED,
        }
    ),
    PatchCandidateStatus.VERIFIED: frozenset({PatchCandidateStatus.SUPERSEDED}),
    PatchCandidateStatus.REJECTED: frozenset(),
    PatchCandidateStatus.SUPERSEDED: frozenset(),
}


def require_task_transition(current: TaskStatus, target: TaskStatus) -> None:
    if target not in _TASK_TRANSITIONS[current]:
        raise ValueError(f"invalid task transition: {current} -> {target}")


def require_issue_transition(current: IssueStatus, target: IssueStatus) -> None:
    if target not in _ISSUE_TRANSITIONS[current]:
        raise ValueError(f"invalid issue transition: {current} -> {target}")


def require_patch_candidate_transition(
    current: PatchCandidateStatus, target: PatchCandidateStatus
) -> None:
    if target not in _PATCH_TRANSITIONS[current]:
        raise ValueError(f"invalid patch candidate transition: {current} -> {target}")
