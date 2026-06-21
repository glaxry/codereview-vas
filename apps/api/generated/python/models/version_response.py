from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset


T = TypeVar("T", bound="VersionResponse")


@_attrs_define
class VersionResponse:
    api_version: str
    contract_version: str
    phase: str

    def to_dict(self) -> dict[str, Any]:
        api_version = self.api_version

        contract_version = self.contract_version

        phase = self.phase

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "api_version": api_version,
                "contract_version": contract_version,
                "phase": phase,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        api_version = d.pop("api_version")

        contract_version = d.pop("contract_version")

        phase = d.pop("phase")

        version_response = cls(
            api_version=api_version,
            contract_version=contract_version,
            phase=phase,
        )

        return version_response
