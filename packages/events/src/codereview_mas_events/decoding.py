"""Versioned tolerant event decoding for additive optional fields."""

from collections.abc import Mapping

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
from pydantic import BaseModel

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
}


def decode_event(payload: Mapping[str, object]) -> Phase0Event:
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
    return event_model.model_validate(cleaned)  # type: ignore[return-value]
