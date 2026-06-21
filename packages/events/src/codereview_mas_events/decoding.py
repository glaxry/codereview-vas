"""Versioned tolerant event decoding for additive optional fields."""

from collections.abc import Mapping
from typing import cast

from codereview_mas_contracts.enums import EventType
from codereview_mas_contracts.messages import (
    Phase0Event,
    TaskCancellationRequestedData,
    TaskCancellationRequestedEvent,
    TaskCancelledData,
    TaskCancelledEvent,
    TaskCompletedData,
    TaskCompletedEvent,
    TaskCreatedData,
    TaskCreatedEvent,
    TaskFailedData,
    TaskFailedEvent,
    TaskStartedData,
    TaskStartedEvent,
    TaskWaitingApprovalData,
    TaskWaitingApprovalEvent,
    WorkerHeartbeatRecordedData,
    WorkerHeartbeatRecordedEvent,
)
from codereview_mas_contracts.worker_messages import (
    Phase1WorkerEvent,
    WorkerCancelledData,
    WorkerCancelledEvent,
    WorkerCompletedData,
    WorkerCompletedEvent,
    WorkerFailedData,
    WorkerFailedEvent,
    WorkerPartiallyCompletedData,
    WorkerPartiallyCompletedEvent,
    WorkerStartedData,
    WorkerStartedEvent,
)
from pydantic import BaseModel

ReviewEvent = Phase0Event | Phase1WorkerEvent

EventModel = type[BaseModel]
PayloadModel = type[BaseModel]

_EVENT_MODELS: Mapping[EventType, tuple[EventModel, PayloadModel]] = {
    EventType.TASK_CREATED_V1: (TaskCreatedEvent, TaskCreatedData),
    EventType.TASK_STARTED_V1: (TaskStartedEvent, TaskStartedData),
    EventType.TASK_WAITING_APPROVAL_V1: (TaskWaitingApprovalEvent, TaskWaitingApprovalData),
    EventType.TASK_COMPLETED_V1: (TaskCompletedEvent, TaskCompletedData),
    EventType.TASK_FAILED_V1: (TaskFailedEvent, TaskFailedData),
    EventType.TASK_CANCELLATION_REQUESTED_V1: (
        TaskCancellationRequestedEvent,
        TaskCancellationRequestedData,
    ),
    EventType.TASK_CANCELLED_V1: (TaskCancelledEvent, TaskCancelledData),
    EventType.WORKER_HEARTBEAT_RECORDED_V1: (
        WorkerHeartbeatRecordedEvent,
        WorkerHeartbeatRecordedData,
    ),
    EventType.WORKER_STARTED_V1: (WorkerStartedEvent, WorkerStartedData),
    EventType.WORKER_COMPLETED_V1: (WorkerCompletedEvent, WorkerCompletedData),
    EventType.WORKER_PARTIALLY_COMPLETED_V1: (
        WorkerPartiallyCompletedEvent,
        WorkerPartiallyCompletedData,
    ),
    EventType.WORKER_FAILED_V1: (WorkerFailedEvent, WorkerFailedData),
    EventType.WORKER_CANCELLED_V1: (WorkerCancelledEvent, WorkerCancelledData),
}


def decode_event(payload: Mapping[str, object]) -> ReviewEvent:
    raw_event_type = payload.get("event_type")
    if not isinstance(raw_event_type, str):
        raise ValueError("event_type must be a string")
    event_type = EventType(raw_event_type)
    event_model, payload_model = _EVENT_MODELS[event_type]
    cleaned = {name: payload[name] for name in event_model.model_fields if name in payload}
    raw_data = payload.get("data")
    if isinstance(raw_data, Mapping):
        cleaned["data"] = {
            name: raw_data[name] for name in payload_model.model_fields if name in raw_data
        }
    return cast(ReviewEvent, event_model.model_validate(cleaned))
