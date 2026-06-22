from datetime import UTC, datetime
from uuid import UUID

from codereview_mas_acp import AcpAdapter
from codereview_mas_contracts.ids import AcpSessionId, EventId, TaskId, TenantId
from codereview_mas_contracts.phase5 import AcpUIEvent, AcpUIEventKind


def test_acp_disconnect_resume_matches_full_projection_without_duplicate_diagnostics() -> None:
    tenant = TenantId(UUID("00000000-0000-4000-8000-000000000801"))
    task = TaskId(UUID("00000000-0000-4000-8000-000000000802"))
    session = AcpSessionId(UUID("00000000-0000-4000-8000-000000000803"))
    now = datetime(2026, 6, 21, 12, 0, tzinfo=UTC)
    events = tuple(
        AcpUIEvent(
            protocol_version="1.0.0",
            event_id=EventId(UUID(f"00000000-0000-4000-8000-{index:012d}")),
            tenant_id=tenant,
            session_id=session,
            task_id=task,
            sequence=index,
            kind=kind,
            occurred_at=now,
        )
        for index, kind in enumerate(
            (AcpUIEventKind.REVIEW_STARTED, AcpUIEventKind.REVIEW_CANCELLED), start=1
        )
    )
    full = AcpAdapter.rebuild(task, events)
    resumed = AcpAdapter.rebuild(
        task,
        (events[0], *AcpAdapter.reconnect(events, events[0].event_id), events[-1]),
    )
    assert resumed.last_sequence == full.last_sequence
    assert resumed.seen_event_ids == full.seen_event_ids
    assert resumed.issue_ids == full.issue_ids
