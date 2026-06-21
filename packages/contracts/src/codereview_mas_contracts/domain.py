"""Evidence, issue, patch, verification, and policy domain contracts."""

import re
from pathlib import PurePosixPath
from typing import Annotated

from pydantic import Field, StringConstraints, model_validator

from .base import GitSha, NonEmptyText, SemVer, Sha256Digest, ShortText, StrictModel, UtcDatetime
from .common import ArtifactRef, CodeLocation, ModelInvocationRef, ToolInvocationRef
from .enums import (
    CheckKind,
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
    VerificationFailureKind,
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
    target_blobs: tuple[TargetBlob, ...] = Field(min_length=1, max_length=3)
    changed_files: tuple[Annotated[str, StringConstraints(min_length=1, max_length=4096)], ...] = (
        Field(min_length=1, max_length=3)
    )
    changed_lines: int = Field(ge=1, le=120)
    intent: NonEmptyText
    hypothesis: NonEmptyText
    assumptions: tuple[NonEmptyText, ...] = Field(default=(), max_length=32)
    risk_flags: tuple[ShortText, ...] = Field(default=(), max_length=32)
    generator: ModelInvocationRef
    generator_version: SemVer
    status: PatchCandidateStatus = PatchCandidateStatus.PROPOSED

    @model_validator(mode="after")
    def validate_diff_scope(self) -> PatchCandidate:
        if self.diff.tenant_id != self.tenant_id:
            raise ValueError("patch diff must belong to the same tenant")
        return self


class TargetBlob(StrictModel):
    path: Annotated[str, StringConstraints(min_length=1, max_length=4096)]
    blob_sha: GitSha

    @model_validator(mode="after")
    def validate_path(self) -> TargetBlob:
        path = PurePosixPath(self.path)
        if path.is_absolute() or ".." in path.parts or "\\" in self.path:
            raise ValueError("target blob path must be a workspace-relative POSIX path")
        return self


class PatchCandidateBatch(StrictModel):
    candidates: tuple[PatchCandidate, ...] = Field(min_length=2, max_length=3)

    @model_validator(mode="after")
    def validate_scope(self) -> PatchCandidateBatch:
        first = self.candidates[0]
        if any(
            candidate.tenant_id != first.tenant_id
            or candidate.task_id != first.task_id
            or candidate.issue_id != first.issue_id
            or candidate.base_sha != first.base_sha
            for candidate in self.candidates[1:]
        ):
            raise ValueError("Patch candidate batch must share tenant, task, Issue and base SHA")
        return self


class TestCommand(StrictModel):
    command_id: ShortText
    kind: CheckKind
    argv: tuple[ShortText, ...] = Field(min_length=1, max_length=64)
    working_directory: Annotated[str, StringConstraints(min_length=1, max_length=4096)] = "."
    timeout_seconds: int = Field(gt=0, le=3600)
    semantic: TestSemantic | None = None

    @model_validator(mode="after")
    def validate_execution_shape(self) -> TestCommand:
        path = PurePosixPath(self.working_directory)
        if path.is_absolute() or ".." in path.parts or "\\" in self.working_directory:
            raise ValueError("working_directory must stay inside the workspace")
        if any(re.search(r"[;&|><`\r\n]", argument) for argument in self.argv):
            raise ValueError("argv entries may not contain shell operators")
        return self


class TestPlan(StrictModel):
    plan_version: SemVer
    base_sha: GitSha
    commands: tuple[TestCommand, ...] = Field(min_length=1, max_length=64)
    timeout_seconds: int = Field(gt=0, le=86_400)
    regression_tests: ArtifactRef | None = None
    policy_version: ShortText


class TestTransition(StrictModel):
    test_id: ShortText
    semantic: TestSemantic
    base_status: CheckStatus
    candidate_status: CheckStatus


class CheckResult(StrictModel):
    check_id: ShortText
    kind: CheckKind
    status: CheckStatus
    duration_ms: int = Field(ge=0)
    output: ArtifactRef | None = None
    failure_kind: VerificationFailureKind | None = None
    tool: ToolInvocationRef
    exit_code: int | None = Field(default=None, ge=-1, le=255)

    @model_validator(mode="after")
    def validate_failure(self) -> CheckResult:
        if self.status in {CheckStatus.FAILED, CheckStatus.ERROR} and self.failure_kind is None:
            raise ValueError("failed and error checks require failure_kind")
        if (
            self.status is CheckStatus.SUSPECTED_FLAKY
            and self.failure_kind is not VerificationFailureKind.FLAKY
        ):
            raise ValueError("suspected flaky checks require flaky failure_kind")
        if self.status is CheckStatus.PASSED and self.failure_kind is not None:
            raise ValueError("passed checks cannot have failure_kind")
        return self


class CoverageDelta(StrictModel):
    changed_lines: int = Field(ge=1)
    covered_changed_lines: int = Field(ge=0)
    diff_line_coverage: float = Field(ge=0.0, le=1.0)
    changed_branches: int = Field(ge=0)
    covered_changed_branches: int = Field(ge=0)
    diff_branch_coverage: float = Field(ge=0.0, le=1.0)
    total_coverage_delta: float = Field(ge=-1.0, le=1.0)

    @model_validator(mode="after")
    def validate_counts(self) -> CoverageDelta:
        if self.covered_changed_lines > self.changed_lines:
            raise ValueError("covered changed lines cannot exceed changed lines")
        if self.covered_changed_branches > self.changed_branches:
            raise ValueError("covered changed branches cannot exceed changed branches")
        return self


class StaticAnalysisDelta(StrictModel):
    baseline_findings: int = Field(ge=0)
    candidate_findings: int = Field(ge=0)
    new_findings: int = Field(ge=0)
    resolved_findings: int = Field(ge=0)


class VerificationResult(StrictModel):
    verification_id: VerificationId
    tenant_id: TenantId
    task_id: TaskId
    candidate_id: CandidateId
    base_sha: GitSha
    baseline: ArtifactRef
    test_plan: ArtifactRef
    result: ArtifactRef
    sandbox_image_digest: Sha256Digest
    checks: tuple[CheckResult, ...] = Field(min_length=1, max_length=256)
    test_transitions: tuple[TestTransition, ...] = Field(default=(), max_length=1024)
    coverage: CoverageDelta | None = None
    static_analysis: StaticAnalysisDelta | None = None
    flaky_tests: tuple[ShortText, ...] = Field(default=(), max_length=256)
    hard_gate_passed: bool
    decision: VerificationDecision
    failure_kind: VerificationFailureKind | None = None
    completed_at: UtcDatetime

    @model_validator(mode="after")
    def validate_artifact_scope(self) -> VerificationResult:
        artifacts = (self.baseline, self.test_plan, self.result)
        if any(artifact.tenant_id != self.tenant_id for artifact in artifacts):
            raise ValueError("verification artifacts must belong to the same tenant")
        if self.hard_gate_passed != (self.decision is VerificationDecision.PASS):
            raise ValueError("hard_gate_passed must agree with decision")
        if self.decision is VerificationDecision.PASS and self.failure_kind is not None:
            raise ValueError("passing verification cannot have failure_kind")
        if self.decision is not VerificationDecision.PASS and self.failure_kind is None:
            raise ValueError("non-passing verification requires failure_kind")
        return self


class CandidateScore(StrictModel):
    candidate_id: CandidateId
    hard_gate_passed: bool
    rank: int | None = Field(default=None, ge=1)
    score_micropoints: int | None = Field(default=None, ge=0, le=1_000_000)
    reasons: tuple[NonEmptyText, ...] = Field(min_length=1, max_length=32)

    @model_validator(mode="after")
    def validate_rank(self) -> CandidateScore:
        ranked = self.rank is not None and self.score_micropoints is not None
        if self.hard_gate_passed != ranked:
            raise ValueError("only hard-gate survivors may be ranked")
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
    candidate_scores: tuple[CandidateScore, ...] = Field(default=(), max_length=64)
    selected_candidate_id: CandidateId | None = None

    @model_validator(mode="after")
    def validate_selection(self) -> PolicyDecision:
        ranked = tuple(score for score in self.candidate_scores if score.hard_gate_passed)
        selected = min(ranked, key=lambda score: score.rank or 1_000_000) if ranked else None
        if self.selected_candidate_id != (selected.candidate_id if selected else None):
            raise ValueError("selected candidate must be the first ranked hard-gate survivor")
        if self.decision is PolicyDecisionKind.ALLOW and selected is None:
            raise ValueError("allow decision requires a selected candidate")
        return self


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
    resolution_actor: ShortText | None = Field(
        default=None, description="Human identity that resolved the conflict."
    )
    resolution_reason: NonEmptyText | None = Field(
        default=None, description="Auditable human resolution rationale."
    )
    resolution_source_artifact: ArtifactRef | None = Field(
        default=None, description="Immutable artifact containing the resolution decision."
    )

    @model_validator(mode="after")
    def validate_resolution(self) -> ConflictSet:
        if len({memory_id.root for memory_id in self.memory_ids}) != len(self.memory_ids):
            raise ValueError("conflict memory_ids must be unique")
        resolved = self.status is ConflictStatus.RESOLVED
        if (
            self.resolution_memory_id is not None
            and self.resolution_memory_id not in self.memory_ids
        ):
            raise ValueError("resolution_memory_id must belong to the conflict set")
        resolution_complete = all(
            value is not None
            for value in (
                self.resolution_memory_id,
                self.resolved_at,
                self.resolution_actor,
                self.resolution_reason,
                self.resolution_source_artifact,
            )
        )
        if resolved != resolution_complete:
            raise ValueError("resolved conflicts require memory, time, actor, reason and source")
        if (
            self.resolution_source_artifact is not None
            and self.resolution_source_artifact.tenant_id != self.tenant_id
        ):
            raise ValueError("conflict resolution artifact must belong to the same tenant")
        return self
