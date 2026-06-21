from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset


T = TypeVar("T", bound="StaticAnalysisDelta")


@_attrs_define
class StaticAnalysisDelta:
    baseline_findings: int
    candidate_findings: int
    new_findings: int
    resolved_findings: int

    def to_dict(self) -> dict[str, Any]:
        baseline_findings = self.baseline_findings

        candidate_findings = self.candidate_findings

        new_findings = self.new_findings

        resolved_findings = self.resolved_findings

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "baseline_findings": baseline_findings,
                "candidate_findings": candidate_findings,
                "new_findings": new_findings,
                "resolved_findings": resolved_findings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        baseline_findings = d.pop("baseline_findings")

        candidate_findings = d.pop("candidate_findings")

        new_findings = d.pop("new_findings")

        resolved_findings = d.pop("resolved_findings")

        static_analysis_delta = cls(
            baseline_findings=baseline_findings,
            candidate_findings=candidate_findings,
            new_findings=new_findings,
            resolved_findings=resolved_findings,
        )

        return static_analysis_delta
