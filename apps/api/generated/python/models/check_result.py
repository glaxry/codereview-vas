from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.check_kind import check_check_kind
from ..models.check_kind import CheckKind
from ..models.check_status import check_check_status
from ..models.check_status import CheckStatus
from ..models.verification_failure_kind import check_verification_failure_kind
from ..models.verification_failure_kind import VerificationFailureKind
from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
    from ..models.artifact_ref import ArtifactRef
    from ..models.tool_invocation_ref import ToolInvocationRef


T = TypeVar("T", bound="CheckResult")


@_attrs_define
class CheckResult:
    check_id: str
    duration_ms: int
    kind: CheckKind
    status: CheckStatus
    tool: ToolInvocationRef
    exit_code: int | None | Unset = UNSET
    failure_kind: None | Unset | VerificationFailureKind = UNSET
    output: ArtifactRef | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.artifact_ref import ArtifactRef
        from ..models.tool_invocation_ref import ToolInvocationRef

        check_id = self.check_id

        duration_ms = self.duration_ms

        kind: str = self.kind

        status: str = self.status

        tool = self.tool.to_dict()

        exit_code: int | None | Unset
        if isinstance(self.exit_code, Unset):
            exit_code = UNSET
        else:
            exit_code = self.exit_code

        failure_kind: None | str | Unset
        if isinstance(self.failure_kind, Unset):
            failure_kind = UNSET
        elif isinstance(self.failure_kind, str):
            failure_kind = self.failure_kind
        else:
            failure_kind = self.failure_kind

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
                "kind": kind,
                "status": status,
                "tool": tool,
            }
        )
        if exit_code is not UNSET:
            field_dict["exit_code"] = exit_code
        if failure_kind is not UNSET:
            field_dict["failure_kind"] = failure_kind
        if output is not UNSET:
            field_dict["output"] = output

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.artifact_ref import ArtifactRef
        from ..models.tool_invocation_ref import ToolInvocationRef

        d = dict(src_dict)
        check_id = d.pop("check_id")

        duration_ms = d.pop("duration_ms")

        kind = check_check_kind(d.pop("kind"))

        status = check_check_status(d.pop("status"))

        tool = ToolInvocationRef.from_dict(d.pop("tool"))

        def _parse_exit_code(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        exit_code = _parse_exit_code(d.pop("exit_code", UNSET))

        def _parse_failure_kind(data: object) -> None | Unset | VerificationFailureKind:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                failure_kind_type_0 = check_verification_failure_kind(data)

                return failure_kind_type_0
            except TypeError, ValueError, AttributeError, KeyError:
                pass
            return cast(None | Unset | VerificationFailureKind, data)

        failure_kind = _parse_failure_kind(d.pop("failure_kind", UNSET))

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
            kind=kind,
            status=status,
            tool=tool,
            exit_code=exit_code,
            failure_kind=failure_kind,
            output=output,
        )

        return check_result
