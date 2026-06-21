from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast
from uuid import UUID

if TYPE_CHECKING:
    from ..models.budget import Budget


T = TypeVar("T", bound="CreateReviewRequest")


@_attrs_define
class CreateReviewRequest:
    base_sha: str
    budget: Budget
    head_sha: str
    policy_version: str
    repository_id: UUID
    strategies: list[str]
    workflow_version: str

    def to_dict(self) -> dict[str, Any]:
        from ..models.budget import Budget

        base_sha = self.base_sha

        budget = self.budget.to_dict()

        head_sha = self.head_sha

        policy_version = self.policy_version

        repository_id = str(self.repository_id)

        strategies = self.strategies

        workflow_version = self.workflow_version

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "base_sha": base_sha,
                "budget": budget,
                "head_sha": head_sha,
                "policy_version": policy_version,
                "repository_id": repository_id,
                "strategies": strategies,
                "workflow_version": workflow_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.budget import Budget

        d = dict(src_dict)
        base_sha = d.pop("base_sha")

        budget = Budget.from_dict(d.pop("budget"))

        head_sha = d.pop("head_sha")

        policy_version = d.pop("policy_version")

        repository_id = UUID(d.pop("repository_id"))

        strategies = cast(list[str], d.pop("strategies"))

        workflow_version = d.pop("workflow_version")

        create_review_request = cls(
            base_sha=base_sha,
            budget=budget,
            head_sha=head_sha,
            policy_version=policy_version,
            repository_id=repository_id,
            strategies=strategies,
            workflow_version=workflow_version,
        )

        return create_review_request
