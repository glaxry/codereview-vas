from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from uuid import UUID


T = TypeVar("T", bound="WebhookAcceptedResponse")


@_attrs_define
class WebhookAcceptedResponse:
    delivery_id: str
    duplicate: bool
    task_id: UUID

    def to_dict(self) -> dict[str, Any]:
        delivery_id = self.delivery_id

        duplicate = self.duplicate

        task_id = str(self.task_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "delivery_id": delivery_id,
                "duplicate": duplicate,
                "task_id": task_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        delivery_id = d.pop("delivery_id")

        duplicate = d.pop("duplicate")

        task_id = UUID(d.pop("task_id"))

        webhook_accepted_response = cls(
            delivery_id=delivery_id,
            duplicate=duplicate,
            task_id=task_id,
        )

        return webhook_accepted_response
