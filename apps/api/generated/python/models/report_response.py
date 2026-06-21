from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast
from uuid import UUID

if TYPE_CHECKING:
    from ..models.artifact_ref import ArtifactRef


T = TypeVar("T", bound="ReportResponse")


@_attrs_define
class ReportResponse:
    json_report: ArtifactRef
    markdown_report: ArtifactRef
    task_id: UUID

    def to_dict(self) -> dict[str, Any]:
        from ..models.artifact_ref import ArtifactRef

        json_report = self.json_report.to_dict()

        markdown_report = self.markdown_report.to_dict()

        task_id = str(self.task_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "json_report": json_report,
                "markdown_report": markdown_report,
                "task_id": task_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.artifact_ref import ArtifactRef

        d = dict(src_dict)
        json_report = ArtifactRef.from_dict(d.pop("json_report"))

        markdown_report = ArtifactRef.from_dict(d.pop("markdown_report"))

        task_id = UUID(d.pop("task_id"))

        report_response = cls(
            json_report=json_report,
            markdown_report=markdown_report,
            task_id=task_id,
        )

        return report_response
