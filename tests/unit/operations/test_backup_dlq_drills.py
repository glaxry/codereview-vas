from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

from codereview_mas_contracts.ids import CommandId, TenantId
from codereview_mas_operations import (
    BackupComponent,
    BackupSource,
    DeadLetter,
    DLQAction,
    DrillStatus,
    FaultScenario,
    InMemoryDLQ,
    create_backup,
    restore_backup,
    run_drill,
)
from pytest import raises

TENANT = TenantId(UUID("00000000-0000-4000-8000-000000000501"))
OTHER_TENANT = TenantId(UUID("00000000-0000-4000-8000-000000000502"))
COMMAND = CommandId(UUID("00000000-0000-4000-8000-000000000503"))
NOW = datetime(2026, 6, 21, 12, 0, tzinfo=UTC)


def test_all_critical_components_round_trip_with_declared_rpo_rto(tmp_path: Path) -> None:
    sources = []
    for component in BackupComponent:
        source = tmp_path / "source" / component.value
        source.mkdir(parents=True)
        (source / "fixture.data").write_text(component.value, encoding="utf-8")
        sources.append(BackupSource(component=component, path=source))
    backup = create_backup(
        sources=tuple(sources),
        archive=tmp_path / "backup.zip",
        captured_at=NOW - timedelta(seconds=30),
        now=NOW,
    )
    assert backup.manifest.rpo_seconds == 30
    recovery = restore_backup(
        archive=backup.archive,
        destination=tmp_path / "restored",
        rto_target_seconds=5,
    )
    assert recovery.rto_met
    assert recovery.restored_entries == 5


def test_dlq_actions_are_tenant_scoped_idempotent_and_audited() -> None:
    queue = InMemoryDLQ()
    letter = DeadLetter(
        tenant_id=TENANT,
        command_id=COMMAND,
        command_type="verify_patch",
        payload_artifact_hash="sha256:" + "a" * 64,
        failure_code="sandbox_timeout",
        attempts=3,
        enqueued_at=NOW,
    )
    queue.enqueue(letter)
    with raises(LookupError):
        queue.act(
            tenant_id=OTHER_TENANT,
            command_id=COMMAND,
            action=DLQAction.INSPECT,
            actor="operator",
            reason="cross tenant probe",
            idempotency_key="phase5:dlq:other",
            now=NOW,
        )
    replayed = queue.act(
        tenant_id=TENANT,
        command_id=COMMAND,
        action=DLQAction.REPLAY,
        actor="operator",
        reason="transient dependency recovered",
        idempotency_key="phase5:dlq:replay",
        now=NOW,
    )
    assert (
        queue.act(
            tenant_id=TENANT,
            command_id=COMMAND,
            action=DLQAction.REPLAY,
            actor="operator",
            reason="transient dependency recovered",
            idempotency_key="phase5:dlq:replay",
            now=NOW,
        )
        == replayed
    )
    assert not queue.inspect(TENANT)
    assert len(queue.audits(TENANT)) == 1


def test_six_required_fault_drills_produce_recoverable_evidence() -> None:
    state = {"failed": False}
    results = []
    for scenario in FaultScenario:
        results.append(
            run_drill(
                scenario=scenario,
                hypothesis="the typed boundary rejects the injected fixture",
                expected="failure is isolated and recovery completes",
                inject=lambda: state.__setitem__("failed", True),
                verify=lambda: state["failed"],
                recover=lambda: state.__setitem__("failed", False),
            )
        )
    assert len(results) == 6
    assert all(result.status is DrillStatus.PASS for result in results)
    assert not state["failed"]
