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
    from ..models.patch_candidate import PatchCandidate


T = TypeVar("T", bound="PatchListResponse")


@_attrs_define
class PatchListResponse:
    task_id: UUID
    candidates: list[PatchCandidate] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.patch_candidate import PatchCandidate

        task_id = str(self.task_id)

        candidates: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.candidates, Unset):
            candidates = []
            for candidates_item_data in self.candidates:
                candidates_item = candidates_item_data.to_dict()
                candidates.append(candidates_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "task_id": task_id,
            }
        )
        if candidates is not UNSET:
            field_dict["candidates"] = candidates

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.patch_candidate import PatchCandidate

        d = dict(src_dict)
        task_id = UUID(d.pop("task_id"))

        _candidates = d.pop("candidates", UNSET)
        candidates: list[PatchCandidate] | Unset = UNSET
        if _candidates is not UNSET:
            candidates = []
            for candidates_item_data in _candidates:
                candidates_item = PatchCandidate.from_dict(candidates_item_data)

                candidates.append(candidates_item)

        patch_list_response = cls(
            task_id=task_id,
            candidates=candidates,
        )

        return patch_list_response
