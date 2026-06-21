from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset


T = TypeVar("T", bound="CodeLocation")


@_attrs_define
class CodeLocation:
    content_hash: str
    end_line: int
    path: str
    start_line: int

    def to_dict(self) -> dict[str, Any]:
        content_hash = self.content_hash

        end_line = self.end_line

        path = self.path

        start_line = self.start_line

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "content_hash": content_hash,
                "end_line": end_line,
                "path": path,
                "start_line": start_line,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        content_hash = d.pop("content_hash")

        end_line = d.pop("end_line")

        path = d.pop("path")

        start_line = d.pop("start_line")

        code_location = cls(
            content_hash=content_hash,
            end_line=end_line,
            path=path,
            start_line=start_line,
        )

        return code_location
