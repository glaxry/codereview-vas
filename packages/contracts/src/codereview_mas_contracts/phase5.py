"""Additive ACP v1 protocol contracts for Phase 5 IDE integration."""

from enum import StrEnum
from typing import Annotated

from pydantic import Field, StringConstraints, model_validator

from .base import (
    GitSha,
    IdempotencyKey,
    NonEmptyText,
    SemVer,
    Sha256Digest,
    ShortText,
    StrictModel,
    UtcDatetime,
)
from .common import ArtifactRef, CodeLocation
from .ids import (
    AcpActionId,
    AcpSessionId,
    CandidateId,
    EventId,
    IssueId,
    RepositoryId,
    TaskId,
    TenantId,
    VerificationId,
)


class AcpCapability(StrEnum):
    TASK_CREATE = "task_create"
    ISSUE_LOCATION = "issue_location"
    CANDIDATE_DIFF = "candidate_diff"
    VERIFICATION_PROGRESS = "verification_progress"
    APPROVAL = "approval"
    RECONNECT = "reconnect"
    LOCAL_SNAPSHOT = "local_snapshot"


class AcpWorkspaceKind(StrEnum):
    REMOTE_COMMIT = "remote_commit"
    LOCAL_SNAPSHOT = "local_snapshot"


class AcpUIEventKind(StrEnum):
    REVIEW_STARTED = "review_started"
    ISSUE_ACCEPTED = "issue_accepted"
    PATCH_CANDIDATE_COMPLETED = "patch_candidate_completed"
    VERIFICATION_PROGRESSED = "verification_progressed"
    POLICY_DECISION_COMPLETED = "policy_decision_completed"
    REVIEW_CANCELLED = "review_cancelled"


class AcpActionKind(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"


class AcpNegotiationRequest(StrictModel):
    supported_versions: tuple[SemVer, ...] = Field(min_length=1, max_length=8)
    requested_capabilities: tuple[AcpCapability, ...] = Field(min_length=1, max_length=16)
    client_name: ShortText


class AcpNegotiationResponse(StrictModel):
    selected_version: SemVer
    capabilities: tuple[AcpCapability, ...] = Field(min_length=1, max_length=16)
    server_name: ShortText


class AcpWorkspaceRef(StrictModel):
    kind: AcpWorkspaceKind
    repository_id: RepositoryId
    base_sha: GitSha
    head_sha: GitSha | None = None
    snapshot_hash: Sha256Digest | None = None
    dirty: bool

    @model_validator(mode="after")
    def source_is_unambiguous(self) -> AcpWorkspaceRef:
        if self.kind is AcpWorkspaceKind.REMOTE_COMMIT:
            if self.head_sha is None or self.snapshot_hash is not None or self.dirty:
                raise ValueError("remote commit requires head_sha and cannot be dirty")
        elif self.snapshot_hash is None or self.head_sha is not None or not self.dirty:
            raise ValueError("local dirty workspace requires snapshot_hash and no head_sha")
        return self


class AcpUIEvent(StrictModel):
    protocol_version: SemVer
    event_id: EventId
    tenant_id: TenantId
    session_id: AcpSessionId
    task_id: TaskId
    sequence: int = Field(ge=1)
    kind: AcpUIEventKind
    occurred_at: UtcDatetime
    issue_id: IssueId | None = None
    candidate_id: CandidateId | None = None
    verification_id: VerificationId | None = None
    location: CodeLocation | None = None
    artifact: ArtifactRef | None = None
    progress_percent: int | None = Field(default=None, ge=0, le=100)
    decision: ShortText | None = None

    @model_validator(mode="after")
    def event_payload_matches_kind(self) -> AcpUIEvent:
        if self.kind is AcpUIEventKind.ISSUE_ACCEPTED and (
            self.issue_id is None or self.location is None
        ):
            raise ValueError("accepted Issue UI events require issue_id and location")
        if self.kind is AcpUIEventKind.PATCH_CANDIDATE_COMPLETED and (
            self.candidate_id is None or self.artifact is None
        ):
            raise ValueError("Patch UI events require candidate_id and diff artifact")
        if self.kind is AcpUIEventKind.VERIFICATION_PROGRESSED and (
            self.verification_id is None or self.progress_percent is None
        ):
            raise ValueError("verification UI events require verification_id and progress")
        if self.kind is AcpUIEventKind.POLICY_DECISION_COMPLETED and self.decision is None:
            raise ValueError("policy UI events require a decision")
        return self


AcpActor = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9._:@-]{2,127}$")]


class AcpActionRequest(StrictModel):
    protocol_version: SemVer
    action_id: AcpActionId
    tenant_id: TenantId
    session_id: AcpSessionId
    task_id: TaskId
    action: AcpActionKind
    target_artifact_hash: Sha256Digest
    actor: AcpActor
    reason: NonEmptyText
    idempotency_key: IdempotencyKey


class AcpActionAudit(StrictModel):
    request: AcpActionRequest
    occurred_at: UtcDatetime
    accepted: bool
    outcome: ShortText
