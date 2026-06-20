import pytest
from codereview_mas_contracts.enums import TaskStatus
from codereview_mas_contracts.ids import EventId
from codereview_mas_contracts.messages import TaskCompletedEvent
from codereview_mas_events.replay import replay_task_projection

from tools.sample_contracts import (
    CANCELLATION_REQUESTED,
    HEARTBEAT,
    TASK_CANCELLED,
    TASK_COMPLETED,
    TASK_CREATED,
    TASK_FAILED,
    TASK_STARTED,
    TASK_WAITING,
)


def test_same_event_sequence_rebuilds_byte_identical_projection() -> None:
    events = (TASK_CREATED, TASK_STARTED, TASK_WAITING, TASK_COMPLETED)

    first = replay_task_projection(events)
    second = replay_task_projection(events)

    assert first.model_dump_json() == second.model_dump_json()
    assert first.status is TaskStatus.COMPLETED
    assert first.version == 4


def test_duplicate_event_does_not_change_projection() -> None:
    unique = (TASK_CREATED, TASK_STARTED, HEARTBEAT, TASK_COMPLETED)
    duplicated = (TASK_CREATED, TASK_CREATED, TASK_STARTED, HEARTBEAT, TASK_COMPLETED)

    assert replay_task_projection(unique) == replay_task_projection(duplicated)


def test_sequence_gap_is_rejected() -> None:
    with pytest.raises(ValueError, match="expected task sequence 2"):
        replay_task_projection((TASK_CREATED, TASK_COMPLETED))


def test_terminal_state_rejects_late_result() -> None:
    late = TaskCompletedEvent.model_validate(
        TASK_COMPLETED.model_copy(update={"sequence": 5, "event_id": EventId.new()}).model_dump(
            mode="json"
        )
    )
    with pytest.raises(ValueError, match="invalid task transition"):
        replay_task_projection((TASK_CREATED, TASK_STARTED, TASK_WAITING, TASK_COMPLETED, late))


def test_failure_and_cancellation_paths_are_replayable() -> None:
    failed = replay_task_projection((TASK_CREATED, TASK_STARTED, TASK_FAILED))
    cancelled = replay_task_projection(
        (TASK_CREATED, TASK_STARTED, CANCELLATION_REQUESTED, TASK_CANCELLED)
    )

    assert failed.status is TaskStatus.FAILED
    assert cancelled.status is TaskStatus.CANCELLED


def test_duplicate_id_with_changed_content_is_rejected() -> None:
    changed = TASK_CREATED.model_copy(update={"subject": "changed-content"})

    with pytest.raises(ValueError, match="reused with different content"):
        replay_task_projection((TASK_CREATED, changed))
