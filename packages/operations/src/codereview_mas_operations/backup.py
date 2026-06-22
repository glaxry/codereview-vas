"""Content-verified backup bundle for disposable test and local readiness drills."""

import hashlib
import os
import time
import zipfile
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path, PurePosixPath

from codereview_mas_contracts.base import Sha256Digest, ShortText, StrictModel, UtcDatetime
from pydantic import Field


class BackupComponent(StrEnum):
    POSTGRESQL = "postgresql"
    ARTIFACT_METADATA = "artifact_metadata"
    ARTIFACT_CONTENT = "artifact_content"
    SCHEMA_REGISTRY = "schema_registry"
    CRITICAL_CONFIG = "critical_config"


class BackupSource(StrictModel):
    component: BackupComponent
    path: Path


class BackupEntry(StrictModel):
    component: BackupComponent
    archive_path: ShortText
    content_hash: Sha256Digest
    size_bytes: int = Field(ge=0)


class BackupManifest(StrictModel):
    format_version: str = Field(pattern=r"^1\.0\.0$")
    captured_at: UtcDatetime
    entries: tuple[BackupEntry, ...] = Field(min_length=5)
    rpo_seconds: int = Field(ge=0)


class BackupResult(StrictModel):
    archive: Path
    manifest_hash: Sha256Digest
    duration_ms: int = Field(ge=0)
    manifest: BackupManifest


class RecoveryResult(StrictModel):
    destination: Path
    restored_entries: int = Field(ge=5)
    duration_ms: int = Field(ge=0)
    rto_target_seconds: int = Field(ge=1)
    rto_met: bool


def _files(source: BackupSource) -> tuple[Path, ...]:
    root = source.path.resolve()
    if not root.exists():
        raise FileNotFoundError(root)
    candidates = (root,) if root.is_file() else tuple(sorted(root.rglob("*")))
    files: list[Path] = []
    for candidate in candidates:
        if candidate.is_symlink():
            raise ValueError("backup sources cannot contain symlinks")
        if candidate.is_file():
            files.append(candidate)
    if not files:
        raise ValueError(f"backup component is empty: {source.component.value}")
    return tuple(files)


def create_backup(
    *,
    sources: tuple[BackupSource, ...],
    archive: Path,
    captured_at: datetime,
    now: datetime,
) -> BackupResult:
    if captured_at.tzinfo is None or now.tzinfo is None:
        raise ValueError("backup timestamps must be timezone-aware")
    if {source.component for source in sources} != set(BackupComponent):
        raise ValueError("backup requires every critical component exactly once")
    started = time.monotonic()
    entries: list[BackupEntry] = []
    payloads: list[tuple[str, bytes]] = []
    for source in sorted(sources, key=lambda value: value.component.value):
        source_root = source.path.resolve()
        for file_path in _files(source):
            relative = (
                file_path.name
                if source_root.is_file()
                else file_path.relative_to(source_root).as_posix()
            )
            archive_path = f"data/{source.component.value}/{relative}"
            content = file_path.read_bytes()
            digest = "sha256:" + hashlib.sha256(content).hexdigest()
            entries.append(
                BackupEntry(
                    component=source.component,
                    archive_path=archive_path,
                    content_hash=digest,
                    size_bytes=len(content),
                )
            )
            payloads.append((archive_path, content))
    manifest = BackupManifest(
        format_version="1.0.0",
        captured_at=captured_at.astimezone(UTC),
        entries=tuple(entries),
        rpo_seconds=max(0, int((now - captured_at).total_seconds())),
    )
    manifest_bytes = (manifest.model_dump_json() + "\n").encode()
    archive.parent.mkdir(parents=True, exist_ok=True)
    temporary = archive.with_name(f".{archive.name}.{os.getpid()}.tmp")
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
            bundle.writestr("manifest.json", manifest_bytes)
            for archive_path, content in payloads:
                bundle.writestr(archive_path, content)
        os.replace(temporary, archive)
    finally:
        temporary.unlink(missing_ok=True)
    return BackupResult(
        archive=archive.resolve(),
        manifest_hash="sha256:" + hashlib.sha256(manifest_bytes).hexdigest(),
        duration_ms=int((time.monotonic() - started) * 1000),
        manifest=manifest,
    )


def restore_backup(*, archive: Path, destination: Path, rto_target_seconds: int) -> RecoveryResult:
    if rto_target_seconds < 1:
        raise ValueError("RTO target must be positive")
    started = time.monotonic()
    root = destination.resolve()
    root.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, "r") as bundle:
        names = bundle.namelist()
        for name in names:
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError("backup archive contains an unsafe path")
        manifest = BackupManifest.model_validate_json(bundle.read("manifest.json"))
        expected = {entry.archive_path: entry for entry in manifest.entries}
        if set(names) != {"manifest.json", *expected}:
            raise ValueError("backup archive entries differ from manifest")
        for name, entry in expected.items():
            content = bundle.read(name)
            digest = "sha256:" + hashlib.sha256(content).hexdigest()
            if digest != entry.content_hash or len(content) != entry.size_bytes:
                raise ValueError("backup entry failed integrity validation")
            target = (root / Path(*PurePosixPath(name).parts)).resolve()
            if not target.is_relative_to(root):
                raise ValueError("restore path escaped destination")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
    elapsed_ms = int((time.monotonic() - started) * 1000)
    return RecoveryResult(
        destination=root,
        restored_entries=len(manifest.entries),
        duration_ms=elapsed_ms,
        rto_target_seconds=rto_target_seconds,
        rto_met=elapsed_ms <= rto_target_seconds * 1000,
    )
