"""Canonical list of top-level Phase 0 contract models."""

from pydantic import BaseModel

from .common import ArtifactRef
from .domain import (
    CheckResult,
    ConflictSet,
    CoverageDelta,
    Evidence,
    MemoryRecord,
    PatchCandidate,
    PolicyDecision,
    ReviewIssue,
    TestPlan,
    TestTransition,
    VerificationResult,
)
from .messages import (
    RequestCancellationCommand,
    StartReviewCommand,
    TaskCancellationRequestedEvent,
    TaskCancelledEvent,
    TaskCompletedEvent,
    TaskCreatedEvent,
    TaskFailedEvent,
    TaskStartedEvent,
    TaskWaitingApprovalEvent,
    WorkerHeartbeatRecordedEvent,
)
from .projection import ReviewTaskProjection

CONTRACT_MODELS: tuple[type[BaseModel], ...] = (
    ArtifactRef,
    Evidence,
    ReviewIssue,
    PatchCandidate,
    VerificationResult,
    PolicyDecision,
    TestPlan,
    TestTransition,
    CheckResult,
    CoverageDelta,
    MemoryRecord,
    ConflictSet,
    StartReviewCommand,
    RequestCancellationCommand,
    TaskCreatedEvent,
    TaskStartedEvent,
    TaskWaitingApprovalEvent,
    TaskCompletedEvent,
    TaskFailedEvent,
    TaskCancellationRequestedEvent,
    TaskCancelledEvent,
    WorkerHeartbeatRecordedEvent,
    ReviewTaskProjection,
)


def schema_slug(model: type[BaseModel]) -> str:
    characters: list[str] = []
    for index, character in enumerate(model.__name__):
        if character.isupper() and index:
            characters.append("-")
        characters.append(character.lower())
    return "".join(characters)
