"""Phase 1 change intelligence, review judgement, and report contracts."""

from typing import Annotated

from pydantic import Field, StringConstraints, model_validator

from .base import GitSha, NonEmptyText, SemVer, Sha256Digest, ShortText, StrictModel, UtcDatetime
from .common import ArtifactRef, CodeLocation, ModelInvocationRef, ToolInvocationRef
from .domain import Evidence, ReviewIssue
from .enums import (
    ContextRelation,
    IssueCategory,
    JudgementDecision,
    ResolutionMethod,
    Severity,
    TrustLabel,
)
from .ids import (
    ContextPackId,
    HypothesisId,
    JudgementId,
    ReportId,
    RepositoryId,
    TaskId,
    TenantId,
)

RepositoryPath = Annotated[str, StringConstraints(min_length=1, max_length=4096)]


def _safe_path(path: str) -> bool:
    normalized = path.replace("\\", "/")
    return not normalized.startswith("/") and ".." not in normalized.split("/")


class ChangedHunk(StrictModel):
    path: RepositoryPath
    old_start: int = Field(ge=0)
    old_lines: int = Field(ge=0)
    new_start: int = Field(ge=0)
    new_lines: int = Field(ge=0)
    patch: NonEmptyText

    @model_validator(mode="after")
    def require_safe_path(self) -> ChangedHunk:
        if not _safe_path(self.path):
            raise ValueError("hunk path must be repository-relative and traversal-free")
        return self


class ChangedFile(StrictModel):
    path: RepositoryPath
    previous_path: RepositoryPath | None = None
    status: Annotated[str, StringConstraints(pattern=r"^(added|modified|deleted|renamed)$")]
    content_hash: Sha256Digest | None = None
    hunks: tuple[ChangedHunk, ...] = Field(default=(), max_length=256)

    @model_validator(mode="after")
    def require_safe_paths(self) -> ChangedFile:
        if not _safe_path(self.path) or (
            self.previous_path is not None and not _safe_path(self.previous_path)
        ):
            raise ValueError("changed file paths must be repository-relative and traversal-free")
        return self


class ParsedSymbol(StrictModel):
    qualified_name: NonEmptyText
    kind: Annotated[str, StringConstraints(pattern=r"^(module|class|function|method)$")]
    location: CodeLocation
    parser: ResolutionMethod
    parser_version: SemVer


class ImpactEdge(StrictModel):
    source_symbol: NonEmptyText
    target_symbol: NonEmptyText
    relation: ContextRelation
    confidence: float = Field(ge=0.0, le=1.0)
    resolution_method: ResolutionMethod


class ChangeSet(StrictModel):
    tenant_id: TenantId
    task_id: TaskId
    repository_id: RepositoryId
    base_sha: GitSha
    head_sha: GitSha
    files: tuple[ChangedFile, ...] = Field(max_length=2048)
    changed_symbols: tuple[ParsedSymbol, ...] = Field(default=(), max_length=4096)
    impact_edges: tuple[ImpactEdge, ...] = Field(default=(), max_length=8192)
    tool_invocations: tuple[ToolInvocationRef, ...] = Field(min_length=1, max_length=32)


class ContextBudget(StrictModel):
    max_items: int = Field(gt=0, le=4096)
    max_symbols: int = Field(gt=0, le=4096)
    max_graph_depth: int = Field(ge=0, le=8)
    max_bytes: int = Field(gt=0, le=10_000_000)
    max_estimated_tokens: int = Field(gt=0, le=1_000_000)
    used_bytes: int = Field(ge=0)
    used_estimated_tokens: int = Field(ge=0)
    truncated: bool

    @model_validator(mode="after")
    def require_within_budget(self) -> ContextBudget:
        if self.used_bytes > self.max_bytes:
            raise ValueError("used_bytes exceeds max_bytes")
        if self.used_estimated_tokens > self.max_estimated_tokens:
            raise ValueError("used_estimated_tokens exceeds max_estimated_tokens")
        return self


class ContextItem(StrictModel):
    artifact: ArtifactRef
    path: RepositoryPath
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    symbol: NonEmptyText | None = None
    relation: ContextRelation
    retrieval_score: float = Field(ge=0.0, le=1.0)
    trust: TrustLabel

    @model_validator(mode="after")
    def require_valid_location(self) -> ContextItem:
        if not _safe_path(self.path):
            raise ValueError("context path must be repository-relative and traversal-free")
        if self.line_end < self.line_start:
            raise ValueError("line_end must be greater than or equal to line_start")
        return self


class ContextPack(StrictModel):
    context_pack_id: ContextPackId
    tenant_id: TenantId
    task_id: TaskId
    repository_id: RepositoryId
    base_sha: GitSha
    head_sha: GitSha
    task: ShortText
    items: tuple[ContextItem, ...] = Field(max_length=4096)
    budget: ContextBudget
    change_set_artifact: ArtifactRef

    @model_validator(mode="after")
    def require_same_tenant(self) -> ContextPack:
        artifacts = (self.change_set_artifact, *(item.artifact for item in self.items))
        if any(artifact.tenant_id != self.tenant_id for artifact in artifacts):
            raise ValueError("context artifacts must belong to the same tenant")
        if len(self.items) > self.budget.max_items:
            raise ValueError("context items exceed max_items")
        return self


class HypothesisEvidenceClaim(StrictModel):
    location: CodeLocation
    observation: NonEmptyText
    expected_behavior: NonEmptyText


class ReviewHypothesis(StrictModel):
    hypothesis_id: HypothesisId
    tenant_id: TenantId
    task_id: TaskId
    category: IssueCategory
    severity: Severity
    confidence: float = Field(ge=0.0, le=1.0)
    title: ShortText
    claim: NonEmptyText
    impact: NonEmptyText
    affected_symbols: tuple[ShortText, ...] = Field(default=(), max_length=256)
    evidence_claims: tuple[HypothesisEvidenceClaim, ...] = Field(min_length=1, max_length=32)
    model_invocation: ModelInvocationRef


class PromptContextContent(StrictModel):
    path: RepositoryPath
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    content: NonEmptyText
    trust: TrustLabel

    @model_validator(mode="after")
    def require_untrusted_repository_content(self) -> PromptContextContent:
        if not _safe_path(self.path) or self.line_end < self.line_start:
            raise ValueError("prompt context location is invalid")
        if self.trust is not TrustLabel.UNTRUSTED_REPOSITORY_CONTENT:
            raise ValueError("repository Prompt content must remain explicitly untrusted")
        return self


class ReviewPromptInput(StrictModel):
    context_pack: ContextPack
    contents: tuple[PromptContextContent, ...] = Field(max_length=4096)
    strategy_id: ShortText

    @model_validator(mode="after")
    def require_pack_alignment(self) -> ReviewPromptInput:
        expected = {(item.path, item.line_start, item.line_end) for item in self.context_pack.items}
        actual = {(item.path, item.line_start, item.line_end) for item in self.contents}
        if not actual.issubset(expected):
            raise ValueError("Prompt content must be sourced from the Context Pack")
        return self


class ReviewHypothesisBatch(StrictModel):
    hypotheses: tuple[ReviewHypothesis, ...] = Field(default=(), max_length=256)


class IssueJudgement(StrictModel):
    judgement_id: JudgementId
    tenant_id: TenantId
    task_id: TaskId
    hypothesis_id: HypothesisId
    decision: JudgementDecision
    grounded: bool
    reasons: tuple[NonEmptyText, ...] = Field(min_length=1, max_length=32)
    evidence: tuple[Evidence, ...] = Field(default=(), max_length=128)
    issue: ReviewIssue | None = None

    @model_validator(mode="after")
    def require_grounded_accepted_issue(self) -> IssueJudgement:
        accepted = self.decision is JudgementDecision.ACCEPTED
        if accepted != (self.grounded and self.issue is not None):
            raise ValueError("accepted judgements require a grounded issue")
        if self.issue is not None and (
            self.issue.tenant_id != self.tenant_id or self.issue.task_id != self.task_id
        ):
            raise ValueError("judged issue must belong to the same tenant and task")
        return self


class IssueJudgementBatch(StrictModel):
    judgements: tuple[IssueJudgement, ...] = Field(default=(), max_length=256)


class ReviewProvenance(StrictModel):
    workflow_version: NonEmptyText
    policy_version: NonEmptyText
    commit_sha: GitSha
    prompt_id: ShortText
    prompt_version: SemVer
    model_profile: ShortText
    model_name: ShortText
    tool_versions: tuple[ToolInvocationRef, ...] = Field(min_length=1, max_length=64)


class ReviewReport(StrictModel):
    report_id: ReportId
    tenant_id: TenantId
    task_id: TaskId
    repository_id: RepositoryId
    base_sha: GitSha
    head_sha: GitSha
    generated_at: UtcDatetime
    issues: tuple[ReviewIssue, ...] = Field(default=(), max_length=2048)
    provenance: ReviewProvenance
    invocation_metadata_artifact: ArtifactRef | None = None
    json_artifact: ArtifactRef | None = None
    markdown_artifact: ArtifactRef | None = None

    @model_validator(mode="after")
    def require_report_scope(self) -> ReviewReport:
        if any(
            issue.tenant_id != self.tenant_id or issue.task_id != self.task_id
            for issue in self.issues
        ):
            raise ValueError("report issues must belong to the same tenant and task")
        artifacts = tuple(
            artifact
            for artifact in (
                self.invocation_metadata_artifact,
                self.json_artifact,
                self.markdown_artifact,
            )
            if artifact is not None
        )
        if any(artifact.tenant_id != self.tenant_id for artifact in artifacts):
            raise ValueError("report artifacts must belong to the same tenant")
        return self
