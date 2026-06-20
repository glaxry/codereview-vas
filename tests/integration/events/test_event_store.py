from uuid import uuid4

import pytest
from codereview_mas_contracts.ids import EventId, TaskId, TenantId
from codereview_mas_contracts.messages import TaskCreatedEvent
from codereview_mas_events import append_event
from codereview_mas_persistence.schema import (
    event_outbox,
    repositories,
    repository_snapshots,
    review_tasks,
    task_events,
    tenants,
)
from sqlalchemy import Engine, func, insert, select, text
from sqlalchemy.exc import DBAPIError

from tools.sample_contracts import TASK_CREATED


def _seed_task(engine: Engine) -> tuple[TenantId, TaskId]:
    tenant_id = TenantId.new()
    task_id = TaskId.new()
    repository_id = uuid4()
    snapshot_id = uuid4()
    with engine.begin() as connection:
        connection.execute(insert(tenants).values(id=tenant_id.root, name=f"tenant-{tenant_id}"))
        connection.execute(
            insert(repositories).values(
                id=repository_id,
                tenant_id=tenant_id.root,
                clone_url="https://example.test/repository.git",
            )
        )
        connection.execute(
            insert(repository_snapshots).values(
                id=snapshot_id,
                tenant_id=tenant_id.root,
                repository_id=repository_id,
                base_sha="a" * 40,
                head_sha="b" * 40,
            )
        )
        connection.execute(
            insert(review_tasks).values(
                id=task_id.root,
                tenant_id=tenant_id.root,
                repository_id=repository_id,
                snapshot_id=snapshot_id,
                base_sha="a" * 40,
                head_sha="b" * 40,
                workflow_version="review-workflow-1",
                policy_version="phase0-policy-1",
                status="queued",
                budget_json={
                    "max_model_tokens": 0,
                    "max_tool_calls": 0,
                    "max_cost_microusd": 0,
                    "timeout_seconds": 60,
                },
            )
        )
    return tenant_id, task_id


def test_append_is_atomic_duplicate_safe_and_append_only(migrated_engine: Engine) -> None:
    tenant_id, task_id = _seed_task(migrated_engine)
    event = TaskCreatedEvent.model_validate(
        TASK_CREATED.model_copy(
            update={
                "event_id": EventId.new(),
                "tenant_id": tenant_id,
                "task_id": task_id,
                "correlation_id": task_id,
            }
        ).model_dump(mode="json")
    )

    with migrated_engine.begin() as connection:
        assert append_event(connection, event) is True

    with migrated_engine.begin() as connection:
        assert append_event(connection, event) is False
        event_count = connection.execute(
            select(func.count())
            .select_from(task_events)
            .where(task_events.c.event_id == event.event_id.root)
        ).scalar_one()
        outbox_count = connection.execute(
            select(func.count())
            .select_from(event_outbox)
            .where(event_outbox.c.event_id == event.event_id.root)
        ).scalar_one()
        task_version = connection.execute(
            select(review_tasks.c.version).where(review_tasks.c.id == task_id.root)
        ).scalar_one()

    assert (event_count, outbox_count, task_version) == (1, 1, 1)

    with pytest.raises(DBAPIError, match="append-only"):
        with migrated_engine.begin() as connection:
            connection.execute(
                text("UPDATE task_events SET event_type = 'tampered' WHERE event_id = :event_id"),
                {"event_id": event.event_id.root},
            )


def test_append_rolls_back_event_outbox_and_projection_together(migrated_engine: Engine) -> None:
    tenant_id, task_id = _seed_task(migrated_engine)
    event = TaskCreatedEvent.model_validate(
        TASK_CREATED.model_copy(
            update={
                "event_id": EventId.new(),
                "tenant_id": tenant_id,
                "task_id": task_id,
                "correlation_id": task_id,
            }
        ).model_dump(mode="json")
    )

    with pytest.raises(RuntimeError, match="force rollback"):
        with migrated_engine.begin() as connection:
            assert append_event(connection, event) is True
            raise RuntimeError("force rollback")

    with migrated_engine.connect() as connection:
        event_count = connection.execute(
            select(func.count())
            .select_from(task_events)
            .where(task_events.c.event_id == event.event_id.root)
        ).scalar_one()
        outbox_count = connection.execute(
            select(func.count())
            .select_from(event_outbox)
            .where(event_outbox.c.event_id == event.event_id.root)
        ).scalar_one()
        task_version = connection.execute(
            select(review_tasks.c.version).where(review_tasks.c.id == task_id.root)
        ).scalar_one()

    assert (event_count, outbox_count, task_version) == (0, 0, 0)


def test_append_rejects_event_id_reused_with_changed_content(migrated_engine: Engine) -> None:
    tenant_id, task_id = _seed_task(migrated_engine)
    event = TaskCreatedEvent.model_validate(
        TASK_CREATED.model_copy(
            update={
                "event_id": EventId.new(),
                "tenant_id": tenant_id,
                "task_id": task_id,
                "correlation_id": task_id,
            }
        ).model_dump(mode="json")
    )
    with migrated_engine.begin() as connection:
        assert append_event(connection, event) is True

    changed = event.model_copy(update={"subject": "different-content"})
    with pytest.raises(ValueError, match="reused with different content"):
        with migrated_engine.begin() as connection:
            append_event(connection, changed)
