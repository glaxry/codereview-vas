from typing import Literal

TaskStatus = Literal["cancelled", "completed", "failed", "queued", "running", "waiting_approval"]

TASK_STATUS_VALUES: set[TaskStatus] = {
    "cancelled",
    "completed",
    "failed",
    "queued",
    "running",
    "waiting_approval",
}


def check_task_status(value: str) -> TaskStatus:
    if value in TASK_STATUS_VALUES:
        return value
    raise TypeError(f"Unexpected value {value!r}. Expected one of {TASK_STATUS_VALUES!r}")
