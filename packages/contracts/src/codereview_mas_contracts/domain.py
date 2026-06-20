"""Evidence, issue, patch, verification, and policy domain contracts."""

from typing import Annotated

from pydantic import Field, StringConstraints, model_validator

from .base import GitSha, NonEmptyText, Sha256Digest, ShortText, StrictModel, UtcDatetime
from .common import ArtifactRef, CodeLocation, ModelInvocationRef, ToolInvocationRef
from .enums import (
    CheckStatus,
    ConflictStatus,
    EvidenceKind,
    IssueCategory,
    IssueStatus,
    MemoryFreshness,
    MemoryType,
    Novelty,
    PatchCandidateStatus,
    PolicyDecisionKind,
    Severity,
    TestSemantic,
    VerificationDecision,
)
from .ids import (
    CandidateId,
    ConflictSetId,
    EvidenceId,
    IssueId,
    MemoryId,
    PolicyDecisionId,
    RepositoryId,
    TaskId,
    TenantId,
    VerificationId,
)


class Evidence(StrictModel):
    evidence_id: EvidenceId
    tenant_id: TenantId
    task_id: TaskId
    kind: EvidenceKind
    summary: NonEmptyText
    artifact: ArtifactRef
    location: CodeLocation | None = None
    strength: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def require_same_tenant(self) -> Evidence:
        if self.artifact.tenant_id != self.tenant_id:
            raise ValueError("artifact and evidence tenant_id must match")
        return self


class ReviewIssue(StrictModel):
    issue_id: IssueId
    tenant_id: TenantId
    task_id: TaskId
    fingerprint: Sha256Digest
    category: IssueCategory
    severity: Severity
    confidence: float = Field(ge=0.0, le=1.0)
    novelty: Novelty
    title: ShortText
    claim: NonEmptyText
    location: CodeLocation
    affected_symbols: tuple[ShortText, ...] = Field(default=(), max_length=256)
    evidence: tuple[Evidence, ...] = Field(min_length=1, max_length=128)
    counter_evidence: tuple[Evidence, ...] = Field(default=(), max_length=128)
    impact: NonEmptyText
    proposed_fix_intent: NonEmptyText | None = None
    detector_versions: tuple[ToolInvocationRef, ...] = Field(default=(), max_length=64)
    status: IssueStatus

    @model_validator(mode="after")
    def validate_evidence_scope(self) -> ReviewIssue:
        for evidence in (*self.evidence, *self.counter_evidence):
            if evidence.tenant_id != self.tenant_id or evidence.task_id != self.task_id:
                raise ValueError("issue evidence must belong to the same tenant and task")
        if self.status is not IssueStatus.HYPOTHESIS and not self.evidence:
            raise ValueError("non-hypothesis issue requires evidence")
        return self


class PatchCandidate(StrictModel):
    candidate_id: CandidateId
    tenant_id: TenantId
    task_id: TaskId
    issue_id: IssueId
    base_sha: GitSha
    diff: ArtifactRef
    changed_files: tuple[Annotated[str, StringConstraints(min_length=1, max_length=4096)], ...] = (
        Field(min_length=1, max_length=3)
    )
    changed_lines: int = Field(ge=1, le=120)
    intent: NonEmptyText
    assumptions: tuple[NonEmptyText, ...] = Field(default=(), max_length=32)
    risk_flags: tuple[ShortText, ...] = Field(default=(), max_length=32)
    generator: ModelInvocationRef
    status: PatchCandidateStatus = PatchCandidateStatus.PROPOSED

    @model_validator(mode="after")
    def validate_diff_scope(self) -> PatchCandidate:
        if self.diff.tenant_id != self.tenant_id:
            raise ValueError("patch diff must belong to the same tenant")
        return self


class TestPlan(StrictModel):
    commands: tuple[NonEmptyText, ...] = Field(min_length=1, max_length=64)
    timeout_seconds: int = Field(gt=0, le=86_400)


class TestTransition(StrictModel):
    test_id: ShortText
    semantic: TestSemantic
    base_status: CheckStatus
    candidate_status: CheckStatus


class CheckResult(StrictModel):
    check_id: ShortText
    status: CheckStatus
    duration_ms: int = Field(ge=0)
    output: ArtifactRef | None = None
    error_code: ShortText | None = None


class CoverageDelta(StrictModel):
    diff_line_coverage: float = Field(ge=0.0, le=1.0)
    diff_branch_coverage: float = Field(ge=0.0, le=1.0)
    total_coverage_delta: float = Field(ge=-1.0, le=1.0)


class VerificationResult(StrictModel):
    verification_id: VerificationId
    tenant_id: TenantId
    task_id: TaskId
    candidate_id: CandidateId
    base_sha: GitSha
    baseline: ArtifactRef
    result: ArtifactRef
    checks: tuple[CheckResult, ...] = Field(min_length=1, max_length=256)
    test_transitions: tuple[TestTransition, ...] = Field(default=(), max_length=1024)
    coverage: CoverageDelta | None = None
    flaky_tests: tuple[ShortText, ...] = Field(default=(), max_length=256)
    hard_gate_passed: bool
    decision: VerificationDecision
    completed_at: UtcDatetime

    @model_validator(mode="after")
    def validate_artifact_scope(self) -> VerificationResult:
        artifacts = (self.baseline, self.result)
        if any(artifact.tenant_id != self.tenant_id for artifact in artifacts):
            raise ValueError("verification artifacts must belong to the same tenant")
        if self.hard_gate_passed != (self.decision is VerificationDecision.PASS):
            raise ValueError("hard_gate_passed must agree with decision")
        return self


class PolicyDecision(StrictModel):
    decision_id: PolicyDecisionId
    tenant_id: TenantId
    repository_id: RepositoryId
    task_id: TaskId
    decision: PolicyDecisionKind
    policy_version: ShortText
    reasons: tuple[NonEmptyText, ...] = Field(min_length=1, max_length=64)
    verification_ids: tuple[VerificationId, ...] = Field(default=(), max_length=64)


class MemoryRecord(StrictModel):
    memory_id: MemoryId
    tenant_id: TenantId
    repository_id: RepositoryId
    memory_type: MemoryType
    statement: NonEmptyText
    valid_from_sha: GitSha
    valid_to_sha: GitSha | None = None
    subject_fingerprints: tuple[Sha256Digest, ...] = Field(min_length=1, max_length=128)
    confidence: float = Field(ge=0.0, le=1.0)
    freshness: MemoryFreshness
    source_artifacts: tuple[ArtifactRef, ...] = Field(min_length=1, max_length=128)
    created_at: UtcDatetime
    invalidated_at: UtcDatetime | None = None

    @model_validator(mode="after")
    def validate_memory_scope(self) -> MemoryRecord:
        if any(artifact.tenant_id != self.tenant_id for artifact in self.source_artifacts):
            raise ValueError("memory artifacts must belong to the same tenant")
        if (self.freshness is MemoryFreshness.INVALIDATED) != (self.invalidated_at is not None):
            raise ValueError("invalidated memories must record invalidated_at")
        return self


class ConflictSet(StrictModel):
    conflict_set_id: ConflictSetId
    tenant_id: TenantId
    repository_id: RepositoryId
    subject_fingerprint: Sha256Digest
    memory_ids: tuple[MemoryId, ...] = Field(min_length=2, max_length=32)
    status: ConflictStatus
    resolution_memory_id: MemoryId | None = None
    resolved_at: UtcDatetime | None = None

    @model_validator(mode="after")
    def validate_resolution(self) -> ConflictSet:
        if len({memory_id.root for memory_id in self.memory_ids}) != len(self.memory_ids):
            raise ValueError("conflict memory_ids must be unique")
        resolved = self.status is ConflictStatus.RESOLVED
        if resolved != (self.resolution_memory_id is not None and self.resolved_at is not None):
            raise ValueError("resolved conflicts require resolution_memory_id and resolved_at")
        if (
            self.resolution_memory_id is not None
            and self.resolution_memory_id not in self.memory_ids
        ):
            raise ValueError("resolution_memory_id must belong to the conflict set")
        return self
