from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.task_status import check_task_status
from ..models.task_status import TaskStatus
from typing import cast
from uuid import UUID


T = TypeVar("T", bound="ReviewAcceptedResponse")


@_attrs_define
class ReviewAcceptedResponse:
    idempotency_key: str
    status: TaskStatus
    task_id: UUID

    def to_dict(self) -> dict[str, Any]:
        idempotency_key = self.idempotency_key

        status: str = self.status

        task_id = str(self.task_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "idempotency_key": idempotency_key,
                "status": status,
                "task_id": task_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        idempotency_key = d.pop("idempotency_key")

        status = check_task_status(d.pop("status"))

        task_id = UUID(d.pop("task_id"))

        review_accepted_response = cls(
            idempotency_key=idempotency_key,
            status=status,
            task_id=task_id,
        )

        return review_accepted_response
