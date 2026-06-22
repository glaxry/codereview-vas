"""Filesystem-backed immutable content-addressed storage for local MVP use."""

import hashlib
import json
import os
import threading
from pathlib import Path

from codereview_mas_contracts.common import ArtifactRef
from codereview_mas_contracts.enums import ArtifactKind, Sensitivity
from codereview_mas_contracts.ids import ArtifactId, TenantId
from codereview_mas_observability import SpanName, Telemetry


class ArtifactNotFoundError(LookupError):
    pass


class ArtifactIntegrityError(RuntimeError):
    pass


class LocalArtifactStore:
    """Store immutable bytes once and keep tenant-scoped reference metadata."""

    def __init__(self, root: Path, *, telemetry: Telemetry | None = None) -> None:
        self._root = root.resolve()
        self._objects = self._root / "objects" / "sha256"
        self._refs = self._root / "refs"
        self._lock = threading.RLock()
        self._telemetry = telemetry
        self._objects.mkdir(parents=True, exist_ok=True)
        self._refs.mkdir(parents=True, exist_ok=True)

    def put_bytes(
        self,
        *,
        tenant_id: TenantId,
        kind: ArtifactKind,
        media_type: str,
        sensitivity: Sensitivity,
        content: bytes,
    ) -> ArtifactRef:
        digest_hex = hashlib.sha256(content).hexdigest()
        if self._telemetry is not None:
            with self._telemetry.span(
                SpanName.ARTIFACT,
                attributes={
                    "tenant.id": str(tenant_id),
                    "artifact.hash": f"sha256:{digest_hex}",
                    "outcome": "persist",
                },
            ):
                return self._put_bytes(
                    tenant_id=tenant_id,
                    kind=kind,
                    media_type=media_type,
                    sensitivity=sensitivity,
                    content=content,
                    digest_hex=digest_hex,
                )
        return self._put_bytes(
            tenant_id=tenant_id,
            kind=kind,
            media_type=media_type,
            sensitivity=sensitivity,
            content=content,
            digest_hex=digest_hex,
        )

    def _put_bytes(
        self,
        *,
        tenant_id: TenantId,
        kind: ArtifactKind,
        media_type: str,
        sensitivity: Sensitivity,
        content: bytes,
        digest_hex: str,
    ) -> ArtifactRef:
        digest = f"sha256:{digest_hex}"
        object_path = self._object_path(digest_hex)
        ref_path = self._ref_path(tenant_id, kind, media_type, digest_hex)
        with self._lock:
            if object_path.exists():
                existing = object_path.read_bytes()
                if hashlib.sha256(existing).hexdigest() != digest_hex:
                    raise ArtifactIntegrityError("stored object hash does not match its path")
            else:
                object_path.parent.mkdir(parents=True, exist_ok=True)
                self._atomic_write(object_path, content)

            if ref_path.exists():
                artifact = ArtifactRef.model_validate_json(ref_path.read_text(encoding="utf-8"))
                if artifact.content_hash != digest or artifact.size_bytes != len(content):
                    raise ArtifactIntegrityError("stored reference metadata does not match content")
                return artifact

            artifact = ArtifactRef(
                tenant_id=tenant_id,
                artifact_id=ArtifactId.new(),
                kind=kind,
                content_hash=digest,
                media_type=media_type,
                size_bytes=len(content),
                sensitivity=sensitivity,
            )
            ref_path.parent.mkdir(parents=True, exist_ok=True)
            self._atomic_write(
                ref_path,
                (artifact.model_dump_json() + "\n").encode("utf-8"),
            )
            return artifact

    def put_json(
        self,
        *,
        tenant_id: TenantId,
        kind: ArtifactKind,
        sensitivity: Sensitivity,
        value: object,
    ) -> ArtifactRef:
        content = json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return self.put_bytes(
            tenant_id=tenant_id,
            kind=kind,
            media_type="application/json",
            sensitivity=sensitivity,
            content=content,
        )

    def get_bytes(self, artifact: ArtifactRef) -> bytes:
        digest_hex = artifact.content_hash.removeprefix("sha256:")
        ref_path = self._ref_path(
            artifact.tenant_id,
            artifact.kind,
            artifact.media_type,
            digest_hex,
        )
        if not ref_path.is_file():
            raise ArtifactNotFoundError(str(artifact.artifact_id))
        stored_ref = ArtifactRef.model_validate_json(ref_path.read_text(encoding="utf-8"))
        if stored_ref != artifact:
            raise ArtifactIntegrityError("artifact reference does not match stored tenant metadata")
        object_path = self._object_path(digest_hex)
        if not object_path.is_file():
            raise ArtifactNotFoundError(str(artifact.artifact_id))
        content = object_path.read_bytes()
        if hashlib.sha256(content).hexdigest() != digest_hex or len(content) != artifact.size_bytes:
            raise ArtifactIntegrityError("artifact body failed integrity validation")
        return content

    def get_json(self, artifact: ArtifactRef) -> object:
        return json.loads(self.get_bytes(artifact))

    def _object_path(self, digest_hex: str) -> Path:
        return self._inside(self._objects / digest_hex[:2] / digest_hex)

    def _ref_path(
        self,
        tenant_id: TenantId,
        kind: ArtifactKind,
        media_type: str,
        digest_hex: str,
    ) -> Path:
        scope = hashlib.sha256(f"{kind.value}\0{media_type}".encode()).hexdigest()[:16]
        return self._inside(self._refs / str(tenant_id) / scope / f"{digest_hex}.json")

    def _inside(self, path: Path) -> Path:
        resolved = path.resolve()
        if not resolved.is_relative_to(self._root):
            raise ArtifactIntegrityError("artifact path escaped configured root")
        return resolved

    @staticmethod
    def _atomic_write(path: Path, content: bytes) -> None:
        temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
        try:
            with temporary.open("xb") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
