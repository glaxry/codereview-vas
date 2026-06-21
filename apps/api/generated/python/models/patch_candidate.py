from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.patch_candidate_status import check_patch_candidate_status
from ..models.patch_candidate_status import PatchCandidateStatus
from ..types import UNSET, Unset
from typing import cast
from uuid import UUID

if TYPE_CHECKING:
    from ..models.artifact_ref import ArtifactRef
    from ..models.model_invocation_ref import ModelInvocationRef


T = TypeVar("T", bound="PatchCandidate")


@_attrs_define
class PatchCandidate:
    base_sha: str
    candidate_id: UUID
    changed_files: list[str]
    changed_lines: int
    diff: ArtifactRef
    generator: ModelInvocationRef
    intent: str
    issue_id: UUID
    task_id: UUID
    tenant_id: UUID
    assumptions: list[str] | Unset = UNSET
    risk_flags: list[str] | Unset = UNSET
    status: PatchCandidateStatus | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.artifact_ref import ArtifactRef
        from ..models.model_invocation_ref import ModelInvocationRef

        base_sha = self.base_sha

        candidate_id = str(self.candidate_id)

        changed_files = self.changed_files

        changed_lines = self.changed_lines

        diff = self.diff.to_dict()

        generator = self.generator.to_dict()

        intent = self.intent

        issue_id = str(self.issue_id)

        task_id = str(self.task_id)

        tenant_id = str(self.tenant_id)

        assumptions: list[str] | Unset = UNSET
        if not isinstance(self.assumptions, Unset):
            assumptions = self.assumptions

        risk_flags: list[str] | Unset = UNSET
        if not isinstance(self.risk_flags, Unset):
            risk_flags = self.risk_flags

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "base_sha": base_sha,
                "candidate_id": candidate_id,
                "changed_files": changed_files,
                "changed_lines": changed_lines,
                "diff": diff,
                "generator": generator,
                "intent": intent,
                "issue_id": issue_id,
                "task_id": task_id,
                "tenant_id": tenant_id,
            }
        )
        if assumptions is not UNSET:
            field_dict["assumptions"] = assumptions
        if risk_flags is not UNSET:
            field_dict["risk_flags"] = risk_flags
        if status is not UNSET:
            field_dict["status"] = status

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.artifact_ref import ArtifactRef
        from ..models.model_invocation_ref import ModelInvocationRef

        d = dict(src_dict)
        base_sha = d.pop("base_sha")

        candidate_id = UUID(d.pop("candidate_id"))

        changed_files = cast(list[str], d.pop("changed_files"))

        changed_lines = d.pop("changed_lines")

        diff = ArtifactRef.from_dict(d.pop("diff"))

        generator = ModelInvocationRef.from_dict(d.pop("generator"))

        intent = d.pop("intent")

        issue_id = UUID(d.pop("issue_id"))

        task_id = UUID(d.pop("task_id"))

        tenant_id = UUID(d.pop("tenant_id"))

        assumptions = cast(list[str], d.pop("assumptions", UNSET))

        risk_flags = cast(list[str], d.pop("risk_flags", UNSET))

        _status = d.pop("status", UNSET)
        status: PatchCandidateStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = check_patch_candidate_status(_status)

        patch_candidate = cls(
            base_sha=base_sha,
            candidate_id=candidate_id,
            changed_files=changed_files,
            changed_lines=changed_lines,
            diff=diff,
            generator=generator,
            intent=intent,
            issue_id=issue_id,
            task_id=task_id,
            tenant_id=tenant_id,
            assumptions=assumptions,
            risk_flags=risk_flags,
            status=status,
        )

        return patch_candidate
