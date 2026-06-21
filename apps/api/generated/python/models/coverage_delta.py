from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset


T = TypeVar("T", bound="CoverageDelta")


@_attrs_define
class CoverageDelta:
    diff_branch_coverage: float
    diff_line_coverage: float
    total_coverage_delta: float

    def to_dict(self) -> dict[str, Any]:
        diff_branch_coverage = self.diff_branch_coverage

        diff_line_coverage = self.diff_line_coverage

        total_coverage_delta = self.total_coverage_delta

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "diff_branch_coverage": diff_branch_coverage,
                "diff_line_coverage": diff_line_coverage,
                "total_coverage_delta": total_coverage_delta,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        diff_branch_coverage = d.pop("diff_branch_coverage")

        diff_line_coverage = d.pop("diff_line_coverage")

        total_coverage_delta = d.pop("total_coverage_delta")

        coverage_delta = cls(
            diff_branch_coverage=diff_branch_coverage,
            diff_line_coverage=diff_line_coverage,
            total_coverage_delta=total_coverage_delta,
        )

        return coverage_delta
