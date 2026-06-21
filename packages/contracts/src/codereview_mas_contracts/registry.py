"""Canonical list of top-level versioned contract models."""

from pydantic import BaseModel

from .api import (
    CancelReviewRequest,
    CreateReviewRequest,
    EventCursor,
    IssueListResponse,
    PatchListResponse,
    ReportResponse,
    ReviewAcceptedResponse,
    ReviewActionRequest,
    ReviewTaskResponse,
    VerificationListResponse,
    VersionResponse,
    WebhookAcceptedResponse,
)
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
from .phase1 import (
    ChangeSet,
    ContextPack,
    IssueJudgement,
    IssueJudgementBatch,
    ReviewHypothesis,
    ReviewHypothesisBatch,
    ReviewPromptInput,
    ReviewReport,
)
from .projection import ReviewTaskProjection
from .worker_messages import (
    AnalyzeChangesCommand,
    BuildReportCommand,
    JudgeIssuesCommand,
    ReviewContextCommand,
    SynthesizePatchCommand,
    VerifyPatchCommand,
    WorkerCancelledEvent,
    WorkerCompletedEvent,
    WorkerExecutionPolicy,
    WorkerFailedEvent,
    WorkerPartiallyCompletedEvent,
    WorkerStartedEvent,
)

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
    ChangeSet,
    ContextPack,
    ReviewHypothesis,
    ReviewHypothesisBatch,
    ReviewPromptInput,
    IssueJudgement,
    IssueJudgementBatch,
    ReviewReport,
    WorkerExecutionPolicy,
    AnalyzeChangesCommand,
    ReviewContextCommand,
    JudgeIssuesCommand,
    SynthesizePatchCommand,
    VerifyPatchCommand,
    BuildReportCommand,
    WorkerStartedEvent,
    WorkerCompletedEvent,
    WorkerPartiallyCompletedEvent,
    WorkerFailedEvent,
    WorkerCancelledEvent,
    CreateReviewRequest,
    ReviewAcceptedResponse,
    ReviewTaskResponse,
    IssueListResponse,
    PatchListResponse,
    ReportResponse,
    CancelReviewRequest,
    EventCursor,
    ReviewActionRequest,
    WebhookAcceptedResponse,
    VersionResponse,
    VerificationListResponse,
)


def schema_slug(model: type[BaseModel]) -> str:
    characters: list[str] = []
    for index, character in enumerate(model.__name__):
        if character.isupper() and index:
            characters.append("-")
        characters.append(character.lower())
    return "".join(characters)
