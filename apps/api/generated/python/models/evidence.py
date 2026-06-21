from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.evidence_kind import check_evidence_kind
from ..models.evidence_kind import EvidenceKind
from ..types import UNSET, Unset
from typing import cast
from uuid import UUID

if TYPE_CHECKING:
    from ..models.artifact_ref import ArtifactRef
    from ..models.code_location import CodeLocation


T = TypeVar("T", bound="Evidence")


@_attrs_define
class Evidence:
    artifact: ArtifactRef
    evidence_id: UUID
    kind: EvidenceKind
    strength: float
    summary: str
    task_id: UUID
    tenant_id: UUID
    location: CodeLocation | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.artifact_ref import ArtifactRef
        from ..models.code_location import CodeLocation

        artifact = self.artifact.to_dict()

        evidence_id = str(self.evidence_id)

        kind: str = self.kind

        strength = self.strength

        summary = self.summary

        task_id = str(self.task_id)

        tenant_id = str(self.tenant_id)

        location: dict[str, Any] | None | Unset
        if isinstance(self.location, Unset):
            location = UNSET
        elif isinstance(self.location, CodeLocation):
            location = self.location.to_dict()
        else:
            location = self.location

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "artifact": artifact,
                "evidence_id": evidence_id,
                "kind": kind,
                "strength": strength,
                "summary": summary,
                "task_id": task_id,
                "tenant_id": tenant_id,
            }
        )
        if location is not UNSET:
            field_dict["location"] = location

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.artifact_ref import ArtifactRef
        from ..models.code_location import CodeLocation

        d = dict(src_dict)
        artifact = ArtifactRef.from_dict(d.pop("artifact"))

        evidence_id = UUID(d.pop("evidence_id"))

        kind = check_evidence_kind(d.pop("kind"))

        strength = d.pop("strength")

        summary = d.pop("summary")

        task_id = UUID(d.pop("task_id"))

        tenant_id = UUID(d.pop("tenant_id"))

        def _parse_location(data: object) -> CodeLocation | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                location_type_0 = CodeLocation.from_dict(data)

                return location_type_0
            except TypeError, ValueError, AttributeError, KeyError:
                pass
            return cast(CodeLocation | None | Unset, data)

        location = _parse_location(d.pop("location", UNSET))

        evidence = cls(
            artifact=artifact,
            evidence_id=evidence_id,
            kind=kind,
            strength=strength,
            summary=summary,
            task_id=task_id,
            tenant_id=tenant_id,
            location=location,
        )

        return evidence
