from datetime import UTC, datetime
from uuid import UUID

from codereview_mas_acp import AcpAdapter, AcpNegotiationError, ActionLedger
from codereview_mas_contracts.ids import (
    AcpActionId,
    AcpSessionId,
    EventId,
    RepositoryId,
    TaskId,
    TenantId,
)
from codereview_mas_contracts.phase5 import (
    AcpActionKind,
    AcpActionRequest,
    AcpCapability,
    AcpNegotiationRequest,
    AcpUIEvent,
    AcpUIEventKind,
    AcpWorkspaceKind,
    AcpWorkspaceRef,
)
from pytest import raises

TENANT = TenantId(UUID("00000000-0000-4000-8000-000000000601"))
TASK = TaskId(UUID("00000000-0000-4000-8000-000000000602"))
SESSION = AcpSessionId(UUID("00000000-0000-4000-8000-000000000603"))
REPOSITORY = RepositoryId(UUID("00000000-0000-4000-8000-000000000604"))
NOW = datetime(2026, 6, 21, 12, 0, tzinfo=UTC)


def _event(sequence: int, kind: AcpUIEventKind) -> AcpUIEvent:
    return AcpUIEvent(
        protocol_version="1.0.0",
        event_id=EventId(UUID(f"00000000-0000-4000-8000-{sequence:012d}")),
        tenant_id=TENANT,
        session_id=SESSION,
        task_id=TASK,
        sequence=sequence,
        kind=kind,
        occurred_at=NOW,
    )


def test_negotiation_requires_common_version_and_returns_capability_intersection() -> None:
    adapter = AcpAdapter()
    response = adapter.negotiate(
        AcpNegotiationRequest(
            supported_versions=("1.0.0",),
            requested_capabilities=(AcpCapability.RECONNECT, AcpCapability.LOCAL_SNAPSHOT),
            client_name="fixture-ide",
        )
    )
    assert response.selected_version == "1.0.0"
    assert response.capabilities == (
        AcpCapability.RECONNECT,
        AcpCapability.LOCAL_SNAPSHOT,
    )
    with raises(AcpNegotiationError):
        adapter.negotiate(
            AcpNegotiationRequest(
                supported_versions=("2.0.0",),
                requested_capabilities=(AcpCapability.RECONNECT,),
                client_name="future-client",
            )
        )
    assert adapter.map_event_type("codereview.issue.accepted.v1") is AcpUIEventKind.ISSUE_ACCEPTED
    with raises(ValueError, match="not mapped"):
        adapter.map_event_type("codereview.unknown.v1")


def test_reconnect_and_duplicate_delivery_rebuild_identical_projection() -> None:
    events = (
        _event(1, AcpUIEventKind.REVIEW_STARTED),
        _event(2, AcpUIEventKind.REVIEW_CANCELLED),
    )
    full = AcpAdapter.rebuild(TASK, events)
    resumed_events = AcpAdapter.reconnect(events, events[0].event_id)
    resumed = AcpAdapter.rebuild(TASK, (events[0], *resumed_events, resumed_events[0]))
    assert resumed.last_sequence == full.last_sequence
    assert resumed.cancelled == full.cancelled
    assert resumed.seen_event_ids == full.seen_event_ids


def test_dirty_workspace_never_uses_remote_head_sha_and_actions_are_idempotent() -> None:
    workspace = AcpWorkspaceRef(
        kind=AcpWorkspaceKind.LOCAL_SNAPSHOT,
        repository_id=REPOSITORY,
        base_sha="a" * 40,
        snapshot_hash="sha256:" + "b" * 64,
        dirty=True,
    )
    assert workspace.head_sha is None
    with raises(ValueError):
        AcpWorkspaceRef(
            kind=AcpWorkspaceKind.LOCAL_SNAPSHOT,
            repository_id=REPOSITORY,
            base_sha="a" * 40,
            head_sha="c" * 40,
            snapshot_hash="sha256:" + "b" * 64,
            dirty=True,
        )
    request = AcpActionRequest(
        protocol_version="1.0.0",
        action_id=AcpActionId(UUID("00000000-0000-4000-8000-000000000605")),
        tenant_id=TENANT,
        session_id=SESSION,
        task_id=TASK,
        action=AcpActionKind.APPROVE,
        target_artifact_hash="sha256:" + "d" * 64,
        actor="maintainer@example.test",
        reason="reviewed verified evidence",
        idempotency_key="phase5:acp:approve",
    )
    ledger = ActionLedger()
    first = ledger.record(request, now=NOW, accepted=True, outcome="recorded")
    second = ledger.record(request, now=NOW, accepted=True, outcome="recorded")
    assert first == second
    assert len(ledger.for_scope(TENANT, TASK)) == 1
