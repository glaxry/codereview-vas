from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.task_status import check_task_status
from ..models.task_status import TaskStatus
from ..types import UNSET, Unset
from typing import cast
from uuid import UUID
import datetime


T = TypeVar("T", bound="ReviewTaskResponse")


@_attrs_define
class ReviewTaskResponse:
    base_sha: str
    created_at: datetime.datetime
    head_sha: str
    repository_id: UUID
    status: TaskStatus
    task_id: UUID
    tenant_id: UUID
    version: int
    completed_at: datetime.datetime | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        base_sha = self.base_sha

        created_at = self.created_at.isoformat()

        head_sha = self.head_sha

        repository_id = str(self.repository_id)

        status: str = self.status

        task_id = str(self.task_id)

        tenant_id = str(self.tenant_id)

        version = self.version

        completed_at: None | str | Unset
        if isinstance(self.completed_at, Unset):
            completed_at = UNSET
        elif isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "base_sha": base_sha,
                "created_at": created_at,
                "head_sha": head_sha,
                "repository_id": repository_id,
                "status": status,
                "task_id": task_id,
                "tenant_id": tenant_id,
                "version": version,
            }
        )
        if completed_at is not UNSET:
            field_dict["completed_at"] = completed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        base_sha = d.pop("base_sha")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        head_sha = d.pop("head_sha")

        repository_id = UUID(d.pop("repository_id"))

        status = check_task_status(d.pop("status"))

        task_id = UUID(d.pop("task_id"))

        tenant_id = UUID(d.pop("tenant_id"))

        version = d.pop("version")

        def _parse_completed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return completed_at_type_0
            except TypeError, ValueError, AttributeError, KeyError:
                pass
            return cast(datetime.datetime | None | Unset, data)

        completed_at = _parse_completed_at(d.pop("completed_at", UNSET))

        review_task_response = cls(
            base_sha=base_sha,
            created_at=created_at,
            head_sha=head_sha,
            repository_id=repository_id,
            status=status,
            task_id=task_id,
            tenant_id=tenant_id,
            version=version,
            completed_at=completed_at,
        )

        return review_task_response
