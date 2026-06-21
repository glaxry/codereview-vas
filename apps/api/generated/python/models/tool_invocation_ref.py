from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from uuid import UUID


T = TypeVar("T", bound="ToolInvocationRef")


@_attrs_define
class ToolInvocationRef:
    invocation_id: UUID
    tool_name: str
    tool_version: str

    def to_dict(self) -> dict[str, Any]:
        invocation_id = str(self.invocation_id)

        tool_name = self.tool_name

        tool_version = self.tool_version

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "invocation_id": invocation_id,
                "tool_name": tool_name,
                "tool_version": tool_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        invocation_id = UUID(d.pop("invocation_id"))

        tool_name = d.pop("tool_name")

        tool_version = d.pop("tool_version")

        tool_invocation_ref = cls(
            invocation_id=invocation_id,
            tool_name=tool_name,
            tool_version=tool_version,
        )

        return tool_invocation_ref
