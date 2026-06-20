"""Rebuildable task projection contract."""

from pydantic import Field

from .base import StrictModel
from .common import ArtifactRef
from .enums import PolicyDecisionKind, TaskStatus
from .ids import CandidateId, EventId, TaskId, TenantId


class IssueCounts(StrictModel):
    critical: int = Field(default=0, ge=0)
    high: int = Field(default=0, ge=0)
    medium: int = Field(default=0, ge=0)
    low: int = Field(default=0, ge=0)
    info: int = Field(default=0, ge=0)


class ReviewTaskProjection(StrictModel):
    tenant_id: TenantId
    task_id: TaskId
    version: int = Field(ge=1)
    status: TaskStatus
    artifact_refs: tuple[ArtifactRef, ...] = Field(default=(), max_length=1024)
    issue_counts: IssueCounts = IssueCounts()
    best_candidate_id: CandidateId | None = None
    final_decision: PolicyDecisionKind | None = None
    last_event_id: EventId
