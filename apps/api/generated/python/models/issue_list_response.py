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
    from ..models.review_issue import ReviewIssue


T = TypeVar("T", bound="IssueListResponse")


@_attrs_define
class IssueListResponse:
    task_id: UUID
    issues: list[ReviewIssue] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.review_issue import ReviewIssue

        task_id = str(self.task_id)

        issues: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.issues, Unset):
            issues = []
            for issues_item_data in self.issues:
                issues_item = issues_item_data.to_dict()
                issues.append(issues_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "task_id": task_id,
            }
        )
        if issues is not UNSET:
            field_dict["issues"] = issues

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.review_issue import ReviewIssue

        d = dict(src_dict)
        task_id = UUID(d.pop("task_id"))

        _issues = d.pop("issues", UNSET)
        issues: list[ReviewIssue] | Unset = UNSET
        if _issues is not UNSET:
            issues = []
            for issues_item_data in _issues:
                issues_item = ReviewIssue.from_dict(issues_item_data)

                issues.append(issues_item)

        issue_list_response = cls(
            task_id=task_id,
            issues=issues,
        )

        return issue_list_response
