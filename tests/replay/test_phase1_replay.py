from codereview_mas_contracts.enums import TaskStatus
from codereview_mas_events import replay_task_projection

from tools.sample_contracts import (
    TASK_COMPLETED,
    TASK_CREATED,
    TASK_STARTED,
    WORKER_COMPLETED,
    WORKER_STARTED,
)


def test_phase1_worker_sequence_replays_deterministically_with_duplicate_delivery() -> None:
    worker_started = WORKER_STARTED.model_copy(update={"sequence": 3})
    worker_completed = WORKER_COMPLETED.model_copy(update={"sequence": 4})
    completed = TASK_COMPLETED.model_copy(update={"sequence": 5})
    ordered = (TASK_CREATED, TASK_STARTED, worker_started, worker_completed, completed)

    first = replay_task_projection(ordered)
    duplicate_delivery = replay_task_projection((*ordered[:4], worker_completed, completed))

    assert first.status is TaskStatus.COMPLETED
    assert first.model_dump_json() == duplicate_delivery.model_dump_json()
