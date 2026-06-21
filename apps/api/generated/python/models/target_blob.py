from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset


T = TypeVar("T", bound="TargetBlob")


@_attrs_define
class TargetBlob:
    blob_sha: str
    path: str

    def to_dict(self) -> dict[str, Any]:
        blob_sha = self.blob_sha

        path = self.path

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "blob_sha": blob_sha,
                "path": path,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        blob_sha = d.pop("blob_sha")

        path = d.pop("path")

        target_blob = cls(
            blob_sha=blob_sha,
            path=path,
        )

        return target_blob
