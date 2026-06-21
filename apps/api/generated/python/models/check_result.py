from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.check_status import check_check_status
from ..models.check_status import CheckStatus
from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
    from ..models.artifact_ref import ArtifactRef


T = TypeVar("T", bound="CheckResult")


@_attrs_define
class CheckResult:
    check_id: str
    duration_ms: int
    status: CheckStatus
    error_code: None | str | Unset = UNSET
    output: ArtifactRef | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.artifact_ref import ArtifactRef

        check_id = self.check_id

        duration_ms = self.duration_ms

        status: str = self.status

        error_code: None | str | Unset
        if isinstance(self.error_code, Unset):
            error_code = UNSET
        else:
            error_code = self.error_code

        output: dict[str, Any] | None | Unset
        if isinstance(self.output, Unset):
            output = UNSET
        elif isinstance(self.output, ArtifactRef):
            output = self.output.to_dict()
        else:
            output = self.output

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "check_id": check_id,
                "duration_ms": duration_ms,
                "status": status,
            }
        )
        if error_code is not UNSET:
            field_dict["error_code"] = error_code
        if output is not UNSET:
            field_dict["output"] = output

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.artifact_ref import ArtifactRef

        d = dict(src_dict)
        check_id = d.pop("check_id")

        duration_ms = d.pop("duration_ms")

        status = check_check_status(d.pop("status"))

        def _parse_error_code(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        error_code = _parse_error_code(d.pop("error_code", UNSET))

        def _parse_output(data: object) -> ArtifactRef | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                output_type_0 = ArtifactRef.from_dict(data)

                return output_type_0
            except TypeError, ValueError, AttributeError, KeyError:
                pass
            return cast(ArtifactRef | None | Unset, data)

        output = _parse_output(d.pop("output", UNSET))

        check_result = cls(
            check_id=check_id,
            duration_ms=duration_ms,
            status=status,
            error_code=error_code,
            output=output,
        )

        return check_result
