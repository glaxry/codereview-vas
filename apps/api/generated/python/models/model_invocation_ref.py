from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from uuid import UUID


T = TypeVar("T", bound="ModelInvocationRef")


@_attrs_define
class ModelInvocationRef:
    invocation_id: UUID
    model_name: str
    model_profile: str
    prompt_id: str
    prompt_version: str

    def to_dict(self) -> dict[str, Any]:
        invocation_id = str(self.invocation_id)

        model_name = self.model_name

        model_profile = self.model_profile

        prompt_id = self.prompt_id

        prompt_version = self.prompt_version

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "invocation_id": invocation_id,
                "model_name": model_name,
                "model_profile": model_profile,
                "prompt_id": prompt_id,
                "prompt_version": prompt_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        invocation_id = UUID(d.pop("invocation_id"))

        model_name = d.pop("model_name")

        model_profile = d.pop("model_profile")

        prompt_id = d.pop("prompt_id")

        prompt_version = d.pop("prompt_version")

        model_invocation_ref = cls(
            invocation_id=invocation_id,
            model_name=model_name,
            model_profile=model_profile,
            prompt_id=prompt_id,
            prompt_version=prompt_version,
        )

        return model_invocation_ref
