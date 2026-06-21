from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast
from uuid import UUID

if TYPE_CHECKING:
    from ..models.verification_result import VerificationResult


T = TypeVar("T", bound="VerificationListResponse")


@_attrs_define
class VerificationListResponse:
    task_id: UUID
    results: list[VerificationResult] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.verification_result import VerificationResult

        task_id = str(self.task_id)

        results: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.results, Unset):
            results = []
            for results_item_data in self.results:
                results_item = results_item_data.to_dict()
                results.append(results_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "task_id": task_id,
            }
        )
        if results is not UNSET:
            field_dict["results"] = results

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.verification_result import VerificationResult

        d = dict(src_dict)
        task_id = UUID(d.pop("task_id"))

        _results = d.pop("results", UNSET)
        results: list[VerificationResult] | Unset = UNSET
        if _results is not UNSET:
            results = []
            for results_item_data in _results:
                results_item = VerificationResult.from_dict(results_item_data)

                results.append(results_item)

        verification_list_response = cls(
            task_id=task_id,
            results=results,
        )

        return verification_list_response
