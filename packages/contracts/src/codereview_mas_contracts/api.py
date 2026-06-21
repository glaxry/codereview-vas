"""Phase 1 control-plane API request and response contracts."""

from typing import Annotated

from pydantic import Field, StringConstraints

from .base import GitSha, IdempotencyKey, ShortText, StrictModel, UtcDatetime
from .common import ArtifactRef, Budget
from .domain import PatchCandidate, ReviewIssue, VerificationResult
from .enums import TaskStatus
from .ids import EventId, RepositoryId, TaskId, TenantId


class CreateReviewRequest(StrictModel):
    repository_id: RepositoryId
    base_sha: GitSha
    head_sha: GitSha
    strategies: tuple[ShortText, ...] = Field(min_length=1, max_length=16)
    policy_version: ShortText
    workflow_version: ShortText
    budget: Budget


class ReviewAcceptedResponse(StrictModel):
    task_id: TaskId
    status: TaskStatus
    idempotency_key: IdempotencyKey


class ReviewTaskResponse(StrictModel):
    tenant_id: TenantId
    task_id: TaskId
    repository_id: RepositoryId
    base_sha: GitSha
    head_sha: GitSha
    status: TaskStatus
    version: int = Field(ge=0)
    created_at: UtcDatetime
    completed_at: UtcDatetime | None = None


class IssueListResponse(StrictModel):
    task_id: TaskId
    issues: tuple[ReviewIssue, ...] = Field(default=(), max_length=2048)


class ReportResponse(StrictModel):
    task_id: TaskId
    json_report: ArtifactRef
    markdown_report: ArtifactRef


class PatchListResponse(StrictModel):
    task_id: TaskId
    candidates: tuple[PatchCandidate, ...] = Field(default=(), max_length=128)


class VerificationListResponse(StrictModel):
    task_id: TaskId
    results: tuple[VerificationResult, ...] = Field(default=(), max_length=128)


class CancelReviewRequest(StrictModel):
    reason: Annotated[str, StringConstraints(min_length=1, max_length=2048)]


class EventCursor(StrictModel):
    event_id: EventId
    sequence: int = Field(ge=1)


class ReviewActionRequest(StrictModel):
    reason: Annotated[str, StringConstraints(min_length=1, max_length=2048)]


class WebhookAcceptedResponse(StrictModel):
    delivery_id: ShortText
    task_id: TaskId
    duplicate: bool


class VersionResponse(StrictModel):
    api_version: ShortText
    contract_version: ShortText
    phase: ShortText
