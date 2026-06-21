from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset


T = TypeVar("T", bound="Budget")


@_attrs_define
class Budget:
    max_cost_microusd: int
    max_model_tokens: int
    max_tool_calls: int
    timeout_seconds: int

    def to_dict(self) -> dict[str, Any]:
        max_cost_microusd = self.max_cost_microusd

        max_model_tokens = self.max_model_tokens

        max_tool_calls = self.max_tool_calls

        timeout_seconds = self.timeout_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "max_cost_microusd": max_cost_microusd,
                "max_model_tokens": max_model_tokens,
                "max_tool_calls": max_tool_calls,
                "timeout_seconds": timeout_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        max_cost_microusd = d.pop("max_cost_microusd")

        max_model_tokens = d.pop("max_model_tokens")

        max_tool_calls = d.pop("max_tool_calls")

        timeout_seconds = d.pop("timeout_seconds")

        budget = cls(
            max_cost_microusd=max_cost_microusd,
            max_model_tokens=max_model_tokens,
            max_tool_calls=max_tool_calls,
            timeout_seconds=timeout_seconds,
        )

        return budget
