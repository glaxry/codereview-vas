"""Transactional append-only event store and outbox writes."""

from codereview_mas_contracts.messages import Phase0Event
from codereview_mas_persistence.schema import event_outbox, review_tasks, task_events
from sqlalchemy import Connection, insert, select, update


def append_event(connection: Connection, event: Phase0Event) -> bool:
    """Append once and enqueue the same event in the transactional outbox.

    Returns False for an identical duplicate. Reusing an event ID with different
    content or supplying a non-contiguous task sequence is rejected.
    """

    serialized = event.model_dump(mode="json")
    existing = connection.execute(
        select(task_events.c.payload_json).where(task_events.c.event_id == event.event_id.root)
    ).scalar_one_or_none()
    if existing is not None:
        if existing != serialized:
            raise ValueError("event_id was reused with different content")
        return False

    current_version = connection.execute(
        select(review_tasks.c.version)
        .where(
            review_tasks.c.tenant_id == event.tenant_id.root,
            review_tasks.c.id == event.task_id.root,
        )
        .with_for_update()
    ).scalar_one()
    if event.sequence != current_version + 1:
        raise ValueError(f"expected sequence {current_version + 1}, received {event.sequence}")

    connection.execute(
        insert(task_events).values(
            event_id=event.event_id.root,
            tenant_id=event.tenant_id.root,
            task_id=event.task_id.root,
            sequence=event.sequence,
            event_type=event.event_type.value,
            wire_major=event.wire_major,
            schema_artifact_version=event.schema_artifact_version,
            producer_json=event.producer.model_dump(mode="json"),
            correlation_id=event.correlation_id.root,
            causation_id=event.causation_id.root,
            artifact_refs_json=[item.model_dump(mode="json") for item in event.artifact_refs],
            payload_json=serialized,
        )
    )
    connection.execute(
        insert(event_outbox).values(
            tenant_id=event.tenant_id.root,
            task_id=event.task_id.root,
            event_id=event.event_id.root,
            event_type=event.event_type.value,
            payload_json=serialized,
        )
    )
    status = getattr(event.data, "status", None)
    if status is not None:
        connection.execute(
            update(review_tasks)
            .where(
                review_tasks.c.tenant_id == event.tenant_id.root,
                review_tasks.c.id == event.task_id.root,
            )
            .values(
                version=event.sequence,
                last_event_id=event.event_id.root,
                status=status.value,
            )
        )
    else:
        connection.execute(
            update(review_tasks)
            .where(
                review_tasks.c.tenant_id == event.tenant_id.root,
                review_tasks.c.id == event.task_id.root,
            )
            .values(version=event.sequence, last_event_id=event.event_id.root)
        )
    return True
