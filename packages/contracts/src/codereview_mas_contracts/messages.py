"""Strict command and event envelopes for Phase 0 task lifecycle messages."""

from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from .base import (
    IdempotencyKey,
    NonEmptyText,
    SemVer,
    ShortText,
    StrictModel,
    UtcDatetime,
    WorkflowVersion,
)
from .common import ArtifactRef, Budget, ErrorDetail, ProducerMetadata, TraceContext
from .enums import CommandType, EventType, TaskStatus
from .ids import CommandId, EventId, TaskId, TenantId


class StartReviewData(StrictModel):
    command_type: Literal[CommandType.START_REVIEW] = CommandType.START_REVIEW
    base_sha: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{40}([0-9a-f]{24})?$")]
    head_sha: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{40}([0-9a-f]{24})?$")]


class RequestCancellationData(StrictModel):
    command_type: Literal[CommandType.REQUEST_CANCELLATION] = CommandType.REQUEST_CANCELLATION
    reason: NonEmptyText


class CommandEnvelope[CommandPayloadT: StrictModel](StrictModel):
    command_id: CommandId
    tenant_id: TenantId
    task_id: TaskId
    idempotency_key: IdempotencyKey
    attempt: int = Field(ge=1, le=100)
    deadline: UtcDatetime
    lease_seconds: int = Field(gt=0, le=86_400)
    trace_context: TraceContext
    workflow_version: WorkflowVersion
    budget: Budget
    data: CommandPayloadT


class TaskCreatedData(StrictModel):
    status: Literal[TaskStatus.QUEUED] = TaskStatus.QUEUED


class TaskStartedData(StrictModel):
    status: Literal[TaskStatus.RUNNING] = TaskStatus.RUNNING


class TaskWaitingApprovalData(StrictModel):
    status: Literal[TaskStatus.WAITING_APPROVAL] = TaskStatus.WAITING_APPROVAL
    reason: NonEmptyText


class TaskCompletedData(StrictModel):
    status: Literal[TaskStatus.COMPLETED] = TaskStatus.COMPLETED
    final_artifact: ArtifactRef


class TaskFailedData(StrictModel):
    status: Literal[TaskStatus.FAILED] = TaskStatus.FAILED
    error: ErrorDetail


class TaskCancellationRequestedData(StrictModel):
    reason: NonEmptyText


class TaskCancelledData(StrictModel):
    status: Literal[TaskStatus.CANCELLED] = TaskStatus.CANCELLED
    reason: NonEmptyText


class WorkerHeartbeatRecordedData(StrictModel):
    worker_id: ShortText
    lease_expires_at: UtcDatetime


class EventEnvelope[EventPayloadT: StrictModel](StrictModel):
    specversion: Literal["1.0"] = "1.0"
    event_id: EventId
    event_type: EventType
    wire_major: Literal[1] = 1
    schema_artifact_version: SemVer
    source: Annotated[str, StringConstraints(pattern=r"^/[a-z0-9/_-]+$")]
    subject: ShortText
    occurred_at: UtcDatetime
    datacontenttype: Literal["application/json"] = "application/json"
    tenant_id: TenantId
    task_id: TaskId
    sequence: int = Field(ge=1)
    producer: ProducerMetadata
    correlation_id: TaskId
    causation_id: CommandId | EventId
    trace_context: TraceContext
    artifact_refs: tuple[ArtifactRef, ...] = Field(default=(), max_length=128)
    data: EventPayloadT


class StartReviewCommand(CommandEnvelope[StartReviewData]):
    pass


class RequestCancellationCommand(CommandEnvelope[RequestCancellationData]):
    pass


class TaskCreatedEvent(EventEnvelope[TaskCreatedData]):
    event_type: Literal[EventType.TASK_CREATED_V1] = EventType.TASK_CREATED_V1


class TaskStartedEvent(EventEnvelope[TaskStartedData]):
    event_type: Literal[EventType.TASK_STARTED_V1] = EventType.TASK_STARTED_V1


class TaskWaitingApprovalEvent(EventEnvelope[TaskWaitingApprovalData]):
    event_type: Literal[EventType.TASK_WAITING_APPROVAL_V1] = EventType.TASK_WAITING_APPROVAL_V1


class TaskCompletedEvent(EventEnvelope[TaskCompletedData]):
    event_type: Literal[EventType.TASK_COMPLETED_V1] = EventType.TASK_COMPLETED_V1


class TaskFailedEvent(EventEnvelope[TaskFailedData]):
    event_type: Literal[EventType.TASK_FAILED_V1] = EventType.TASK_FAILED_V1


class TaskCancellationRequestedEvent(EventEnvelope[TaskCancellationRequestedData]):
    event_type: Literal[EventType.TASK_CANCELLATION_REQUESTED_V1] = (
        EventType.TASK_CANCELLATION_REQUESTED_V1
    )


class TaskCancelledEvent(EventEnvelope[TaskCancelledData]):
    event_type: Literal[EventType.TASK_CANCELLED_V1] = EventType.TASK_CANCELLED_V1


class WorkerHeartbeatRecordedEvent(EventEnvelope[WorkerHeartbeatRecordedData]):
    event_type: Literal[EventType.WORKER_HEARTBEAT_RECORDED_V1] = (
        EventType.WORKER_HEARTBEAT_RECORDED_V1
    )


Phase0Event = Annotated[
    TaskCreatedEvent
    | TaskStartedEvent
    | TaskWaitingApprovalEvent
    | TaskCompletedEvent
    | TaskFailedEvent
    | TaskCancellationRequestedEvent
    | TaskCancelledEvent
    | WorkerHeartbeatRecordedEvent,
    Field(discriminator="event_type"),
]
