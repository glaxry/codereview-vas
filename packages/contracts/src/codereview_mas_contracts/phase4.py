"""Phase 4 verified-memory contracts."""

from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from .base import GitSha, SemVer, StrictModel, UtcDatetime
from .common import ArtifactRef
from .enums import (
    MemoryLifecycleState,
    MemorySourceKind,
    MemoryVerificationMethod,
    MemoryVerificationStatus,
)
from .ids import (
    IssueId,
    MemoryId,
    MemoryUsageId,
    RepositoryId,
    SupersedesEdgeId,
    TaskId,
    TenantId,
    VerificationId,
)

BranchScope = Annotated[
    str,
    StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,254}$"),
]
SubjectFingerprint = Annotated[
    str,
    StringConstraints(
        min_length=3,
        max_length=1024,
        pattern=r"^(symbol|path|contract|policy|case):[^\r\n]+$",
    ),
]
MemoryStatement = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=8192)
]
Identity = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=256)]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=2048)]


class ValidityRange(StrictModel):
    branch_scope: BranchScope = Field(description="Repository branch or branch pattern scope.")
    valid_from_commit: GitSha = Field(description="First commit at which the fact is valid.")
    valid_to_commit: GitSha | None = Field(
        default=None,
        description="Last valid commit when the range has been closed.",
    )


class MemoryVerification(StrictModel):
    status: MemoryVerificationStatus = Field(description="Explicit verification state.")
    method: MemoryVerificationMethod = Field(description="Evidence method used for verification.")
    source_kind: MemorySourceKind = Field(description="Origin category used by the write gate.")
    verifier_identity: Identity = Field(
        description="Tool identity or human actor that verified the fact."
    )
    verified_at: UtcDatetime = Field(description="UTC verification timestamp.")
    evidence_artifacts: tuple[ArtifactRef, ...] = Field(
        min_length=1,
        max_length=32,
        description="Immutable artifacts that support the verification decision.",
    )

    @model_validator(mode="after")
    def validate_method_source(self) -> MemoryVerification:
        expected = {
            MemoryVerificationMethod.DETERMINISTIC_TOOL: MemorySourceKind.TOOL_FACT,
            MemoryVerificationMethod.FAIL_TO_PASS: MemorySourceKind.FAIL_TO_PASS_CASE,
            MemoryVerificationMethod.HUMAN_CONFIRMATION: MemorySourceKind.HUMAN_CONFIRMATION,
            MemoryVerificationMethod.REPEATED_PROCEDURE: MemorySourceKind.REPEATED_PROCEDURE,
        }
        if expected[self.method] is not self.source_kind:
            raise ValueError("verification method and source kind must agree")
        return self


class _VerifiedMemory(StrictModel):
    memory_id: MemoryId = Field(description="Stable memory identifier.")
    tenant_id: TenantId = Field(description="Owning tenant.")
    repository_id: RepositoryId = Field(description="Owning repository.")
    validity: ValidityRange = Field(description="Commit-aware validity range.")
    subject_fingerprints: tuple[SubjectFingerprint, ...] = Field(
        min_length=1,
        max_length=128,
        description="Symbols, paths, contracts or policies affected by this memory.",
    )
    statement: MemoryStatement = Field(description="Verified statement; never raw Agent output.")
    source_artifacts: tuple[ArtifactRef, ...] = Field(
        min_length=1,
        max_length=128,
        description="Immutable provenance artifacts.",
    )
    verification: MemoryVerification = Field(description="Verified-only write-gate evidence.")
    confidence: float = Field(ge=0.0, le=1.0, description="Calibrated confidence.")
    freshness: MemoryLifecycleState = Field(description="Commit-aware lifecycle state.")
    created_by: Identity = Field(description="Curator implementation or human actor.")
    created_at: UtcDatetime = Field(description="UTC creation timestamp.")
    schema_version: Literal[1] = Field(default=1, description="Memory object schema version.")

    @model_validator(mode="after")
    def validate_tenant_provenance(self) -> _VerifiedMemory:
        artifacts = (*self.source_artifacts, *self.verification.evidence_artifacts)
        if any(artifact.tenant_id != self.tenant_id for artifact in artifacts):
            raise ValueError("all memory provenance artifacts must belong to the same tenant")
        return self


class SemanticFact(_VerifiedMemory):
    fact_kind: Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{2,63}$")] = Field(
        description="Closed-by-policy semantic fact category."
    )


class EpisodicCase(_VerifiedMemory):
    task_id: TaskId = Field(description="Completed review task that produced the case.")
    issue_id: IssueId = Field(description="Grounded and accepted Issue represented by the case.")
    verification_id: VerificationId = Field(description="Fail-to-pass verification run.")

    @model_validator(mode="after")
    def require_fail_to_pass(self) -> EpisodicCase:
        if self.verification.method is not MemoryVerificationMethod.FAIL_TO_PASS:
            raise ValueError("episodic cases require fail-to-pass verification")
        return self


class ProceduralPolicy(_VerifiedMemory):
    policy_key: Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_.-]{2,127}$")] = Field(
        description="Stable repository policy key."
    )
    policy_version: SemVer = Field(description="Version of the verified procedure.")
    approved_by: Identity = Field(description="Human actor that approved the procedure.")

    @model_validator(mode="after")
    def require_human_confirmation(self) -> ProceduralPolicy:
        if self.verification.method is not MemoryVerificationMethod.HUMAN_CONFIRMATION:
            raise ValueError("procedural policies require human confirmation")
        return self


class SupersedesEdge(StrictModel):
    edge_id: SupersedesEdgeId = Field(description="Stable edge identifier.")
    tenant_id: TenantId = Field(description="Owning tenant.")
    repository_id: RepositoryId = Field(description="Owning repository.")
    superseding_memory_id: MemoryId = Field(description="New memory that supersedes the old one.")
    superseded_memory_id: MemoryId = Field(description="Older memory being superseded.")
    actor_identity: Identity = Field(description="Human actor that approved supersession.")
    reason: Reason = Field(description="Auditable reason for supersession.")
    source_artifact: ArtifactRef = Field(description="Immutable human-decision artifact.")
    created_at: UtcDatetime = Field(description="UTC edge creation timestamp.")

    @model_validator(mode="after")
    def validate_edge(self) -> SupersedesEdge:
        if self.superseding_memory_id == self.superseded_memory_id:
            raise ValueError("a memory cannot supersede itself")
        if self.source_artifact.tenant_id != self.tenant_id:
            raise ValueError("supersedes source artifact must belong to the same tenant")
        return self


class MemoryUsage(StrictModel):
    usage_id: MemoryUsageId = Field(description="Stable usage identifier.")
    tenant_id: TenantId = Field(description="Owning tenant.")
    repository_id: RepositoryId = Field(description="Owning repository.")
    task_id: TaskId = Field(description="Task that consumed the memory/index.")
    memory_ids: tuple[MemoryId, ...] = Field(
        default=(), max_length=256, description="Memories actually injected into the task."
    )
    memory_artifact: ArtifactRef | None = Field(
        default=None, description="Immutable artifact containing the selected memories."
    )
    index_artifact: ArtifactRef = Field(
        description="Immutable active index artifact used by the task."
    )
    used_at: UtcDatetime = Field(description="UTC usage timestamp.")

    @model_validator(mode="after")
    def validate_usage_scope(self) -> MemoryUsage:
        artifacts = (self.index_artifact,) + (
            (self.memory_artifact,) if self.memory_artifact is not None else ()
        )
        if any(artifact.tenant_id != self.tenant_id for artifact in artifacts):
            raise ValueError("usage artifacts must belong to the same tenant")
        return self
