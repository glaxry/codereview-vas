"""Deterministic, duplicate-safe task projection replay."""

from collections.abc import Iterable

from codereview_mas_contracts.common import ArtifactRef
from codereview_mas_contracts.enums import TaskStatus
from codereview_mas_contracts.messages import (
    TaskCancelledEvent,
    TaskCompletedEvent,
    TaskCreatedEvent,
    TaskFailedEvent,
    TaskStartedEvent,
    TaskWaitingApprovalEvent,
)
from codereview_mas_contracts.projection import ReviewTaskProjection
from codereview_mas_contracts.state_machines import require_task_transition

from codereview_mas_events.decoding import ReviewEvent


def replay_task_projection(events: Iterable[ReviewEvent]) -> ReviewTaskProjection:
    projection: ReviewTaskProjection | None = None
    seen: dict[str, str] = {}

    for event in events:
        event_key = str(event.event_id)
        serialized = event.model_dump_json()
        if event_key in seen:
            if seen[event_key] != serialized:
                raise ValueError(f"event_id {event_key} was reused with different content")
            continue
        seen[event_key] = serialized

        if projection is None:
            if not isinstance(event, TaskCreatedEvent) or event.sequence != 1:
                raise ValueError("first task event must be TaskCreatedEvent with sequence 1")
            projection = ReviewTaskProjection(
                tenant_id=event.tenant_id,
                task_id=event.task_id,
                version=event.sequence,
                status=TaskStatus.QUEUED,
                artifact_refs=event.artifact_refs,
                last_event_id=event.event_id,
            )
            continue

        if event.tenant_id != projection.tenant_id or event.task_id != projection.task_id:
            raise ValueError("all replayed events must belong to the same tenant and task")
        if event.sequence != projection.version + 1:
            raise ValueError(
                f"expected task sequence {projection.version + 1}, received {event.sequence}"
            )

        next_status = _status_after(event, projection.status)
        artifacts = _merge_artifacts(projection, event)
        projection = projection.model_copy(
            update={
                "version": event.sequence,
                "status": next_status,
                "artifact_refs": artifacts,
                "last_event_id": event.event_id,
            }
        )

    if projection is None:
        raise ValueError("at least one event is required")
    return projection


def _status_after(event: ReviewEvent, current: TaskStatus) -> TaskStatus:
    target: TaskStatus | None = None
    if isinstance(event, TaskStartedEvent):
        target = TaskStatus.RUNNING
    elif isinstance(event, TaskWaitingApprovalEvent):
        target = TaskStatus.WAITING_APPROVAL
    elif isinstance(event, TaskCompletedEvent):
        target = TaskStatus.COMPLETED
    elif isinstance(event, TaskFailedEvent):
        target = TaskStatus.FAILED
    elif isinstance(event, TaskCancelledEvent):
        target = TaskStatus.CANCELLED
    if target is not None:
        require_task_transition(current, target)
        return target
    return current


def _merge_artifacts(
    projection: ReviewTaskProjection, event: ReviewEvent
) -> tuple[ArtifactRef, ...]:
    by_id = {str(artifact.artifact_id): artifact for artifact in projection.artifact_refs}
    by_id.update({str(artifact.artifact_id): artifact for artifact in event.artifact_refs})
    return tuple(by_id[key] for key in sorted(by_id))
