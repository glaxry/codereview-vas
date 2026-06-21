from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.check_status import check_check_status
from ..models.check_status import CheckStatus
from ..models.test_semantic import check_test_semantic
from ..models.test_semantic import TestSemantic
from typing import cast


T = TypeVar("T", bound="TestTransition")


@_attrs_define
class TestTransition:
    base_status: CheckStatus
    candidate_status: CheckStatus
    semantic: TestSemantic
    test_id: str

    def to_dict(self) -> dict[str, Any]:
        base_status: str = self.base_status

        candidate_status: str = self.candidate_status

        semantic: str = self.semantic

        test_id = self.test_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "base_status": base_status,
                "candidate_status": candidate_status,
                "semantic": semantic,
                "test_id": test_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        base_status = check_check_status(d.pop("base_status"))

        candidate_status = check_check_status(d.pop("candidate_status"))

        semantic = check_test_semantic(d.pop("semantic"))

        test_id = d.pop("test_id")

        test_transition = cls(
            base_status=base_status,
            candidate_status=candidate_status,
            semantic=semantic,
            test_id=test_id,
        )

        return test_transition
