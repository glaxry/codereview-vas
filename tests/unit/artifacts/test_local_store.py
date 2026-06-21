from pathlib import Path

import pytest
from codereview_mas_artifacts import (
    ArtifactIntegrityError,
    ArtifactNotFoundError,
    LocalArtifactStore,
)
from codereview_mas_contracts.enums import ArtifactKind, Sensitivity
from codereview_mas_contracts.ids import TenantId


def test_artifact_store_is_content_addressed_and_idempotent(tmp_path: Path) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    tenant = TenantId.new()
    first = store.put_bytes(
        tenant_id=tenant,
        kind=ArtifactKind.TOOL_OUTPUT,
        media_type="text/plain",
        sensitivity=Sensitivity.INTERNAL,
        content=b"immutable",
    )
    duplicate = store.put_bytes(
        tenant_id=tenant,
        kind=ArtifactKind.TOOL_OUTPUT,
        media_type="text/plain",
        sensitivity=Sensitivity.INTERNAL,
        content=b"immutable",
    )

    assert first == duplicate
    assert store.get_bytes(first) == b"immutable"


def test_artifact_store_enforces_tenant_reference(tmp_path: Path) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    artifact = store.put_bytes(
        tenant_id=TenantId.new(),
        kind=ArtifactKind.TOOL_OUTPUT,
        media_type="text/plain",
        sensitivity=Sensitivity.INTERNAL,
        content=b"tenant data",
    )
    forged = artifact.model_copy(update={"tenant_id": TenantId.new()})

    with pytest.raises(ArtifactNotFoundError):
        store.get_bytes(forged)


def test_artifact_store_detects_body_tampering(tmp_path: Path) -> None:
    root = tmp_path / "artifacts"
    store = LocalArtifactStore(root)
    artifact = store.put_bytes(
        tenant_id=TenantId.new(),
        kind=ArtifactKind.TOOL_OUTPUT,
        media_type="text/plain",
        sensitivity=Sensitivity.INTERNAL,
        content=b"trusted hash",
    )
    digest = artifact.content_hash.removeprefix("sha256:")
    (root / "objects" / "sha256" / digest[:2] / digest).write_bytes(b"tampered")

    with pytest.raises(ArtifactIntegrityError):
        store.get_bytes(artifact)
