from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.artifact_kind import ArtifactKind
from ..models.artifact_kind import check_artifact_kind
from ..models.sensitivity import check_sensitivity
from ..models.sensitivity import Sensitivity
from typing import cast
from uuid import UUID


T = TypeVar("T", bound="ArtifactRef")


@_attrs_define
class ArtifactRef:
    artifact_id: UUID
    content_hash: str
    kind: ArtifactKind
    media_type: str
    sensitivity: Sensitivity
    size_bytes: int
    tenant_id: UUID

    def to_dict(self) -> dict[str, Any]:
        artifact_id = str(self.artifact_id)

        content_hash = self.content_hash

        kind: str = self.kind

        media_type = self.media_type

        sensitivity: str = self.sensitivity

        size_bytes = self.size_bytes

        tenant_id = str(self.tenant_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "artifact_id": artifact_id,
                "content_hash": content_hash,
                "kind": kind,
                "media_type": media_type,
                "sensitivity": sensitivity,
                "size_bytes": size_bytes,
                "tenant_id": tenant_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        artifact_id = UUID(d.pop("artifact_id"))

        content_hash = d.pop("content_hash")

        kind = check_artifact_kind(d.pop("kind"))

        media_type = d.pop("media_type")

        sensitivity = check_sensitivity(d.pop("sensitivity"))

        size_bytes = d.pop("size_bytes")

        tenant_id = UUID(d.pop("tenant_id"))

        artifact_ref = cls(
            artifact_id=artifact_id,
            content_hash=content_hash,
            kind=kind,
            media_type=media_type,
            sensitivity=sensitivity,
            size_bytes=size_bytes,
            tenant_id=tenant_id,
        )

        return artifact_ref
