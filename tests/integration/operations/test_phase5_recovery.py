from datetime import UTC, datetime, timedelta
from pathlib import Path

from codereview_mas_operations import (
    BackupComponent,
    BackupSource,
    create_backup,
    restore_backup,
)


def test_phase5_fixture_backup_restores_every_critical_component_within_rto(tmp_path: Path) -> None:
    sources = []
    for component in BackupComponent:
        root = tmp_path / "source" / component.value
        root.mkdir(parents=True)
        (root / "evidence.bin").write_bytes((component.value * 20).encode())
        sources.append(BackupSource(component=component, path=root))
    now = datetime.now(UTC)
    backup = create_backup(
        sources=tuple(sources),
        archive=tmp_path / "phase5.zip",
        captured_at=now - timedelta(seconds=45),
        now=now,
    )
    recovery = restore_backup(
        archive=backup.archive,
        destination=tmp_path / "recovery",
        rto_target_seconds=5,
    )
    assert backup.manifest.rpo_seconds <= 60
    assert recovery.rto_met
    assert recovery.restored_entries == len(BackupComponent)
