"""Phase 1 Worker commands, lifecycle events, and execution policies."""

from typing import Annotated, Literal

from pydantic import Field, model_validator

from .base import GitSha, NonEmptyText, SemVer, ShortText, StrictModel, UtcDatetime
from .common import ArtifactRef, ErrorDetail
from .enums import (
    CommandType,
    EventType,
    NetworkAccess,
    RepositoryAccess,
    WorkerErrorCode,
    WorkerKind,
    WorkerOutcome,
)
from .ids import RepositoryId, WorkerRunId
from .messages import CommandEnvelope, EventEnvelope


class RetryRule(StrictModel):
    error_code: WorkerErrorCode
    retryable: bool
    max_attempts: int = Field(ge=1, le=10)
    initial_backoff_seconds: int = Field(ge=0, le=3600)
    max_backoff_seconds: int = Field(ge=0, le=86_400)


class WorkerExecutionPolicy(StrictModel):
    worker: WorkerKind
    repository_access: RepositoryAccess
    workspace_write: bool
    network_access: NetworkAccess
    allowed_network_hosts: tuple[ShortText, ...] = Field(default=(), max_length=32)
    model_access: bool
    execute_repository_code: bool
    write_long_term_memory: bool
    allowed_tools: tuple[ShortText, ...] = Field(max_length=32)
    call_timeout_seconds: int = Field(gt=0, le=3600)
    heartbeat_timeout_seconds: int = Field(gt=0, le=3600)
    max_attempts: int = Field(ge=1, le=10)
    retry_rules: tuple[RetryRule, ...] = Field(min_length=1, max_length=32)

    @model_validator(mode="after")
    def validate_permissions(self) -> WorkerExecutionPolicy:
        if self.network_access is NetworkAccess.DENY and self.allowed_network_hosts:
            raise ValueError("deny-network workers cannot have allowed hosts")
        if self.execute_repository_code and self.worker is not WorkerKind.VERIFICATION:
            raise ValueError("only the Verification Worker may execute repository code")
        if self.worker is WorkerKind.VERIFICATION and self.execute_repository_code:
            if not self.workspace_write or self.model_access:
                raise ValueError(
                    "Verification execution requires workspace write and no model access"
                )
            if self.network_access is not NetworkAccess.DENY:
                raise ValueError("Verification execution must deny network access")
        return self


class WorkerInput(StrictModel):
    command_type: CommandType
    input_artifact_refs: tuple[ArtifactRef, ...] = Field(default=(), max_length=128)


class AnalyzeChangesData(WorkerInput):
    command_type: Literal[CommandType.ANALYZE_CHANGES] = CommandType.ANALYZE_CHANGES
    repository_id: RepositoryId
    base_sha: GitSha
    head_sha: GitSha
    parser_version: SemVer
    max_files: int = Field(gt=0, le=4096)
    max_symbols: int = Field(gt=0, le=4096)
    max_graph_depth: int = Field(ge=0, le=8)
    max_context_bytes: int = Field(gt=0, le=10_000_000)


class ReviewContextData(WorkerInput):
    command_type: Literal[CommandType.REVIEW_CONTEXT] = CommandType.REVIEW_CONTEXT
    context_pack: ArtifactRef
    strategy_id: ShortText
    model_profile: ShortText
    prompt_id: ShortText
    prompt_version: SemVer


class JudgeIssuesData(WorkerInput):
    command_type: Literal[CommandType.JUDGE_ISSUES] = CommandType.JUDGE_ISSUES
    hypotheses: ArtifactRef
    context_pack: ArtifactRef
    policy_version: ShortText


class BuildReportData(WorkerInput):
    command_type: Literal[CommandType.BUILD_REPORT] = CommandType.BUILD_REPORT
    judgements: ArtifactRef
    report_version: SemVer


class SynthesizePatchData(WorkerInput):
    command_type: Literal[CommandType.SYNTHESIZE_PATCH] = CommandType.SYNTHESIZE_PATCH
    accepted_issue: ArtifactRef
    context_pack: ArtifactRef
    base_sha: GitSha
    candidate_count: int = Field(ge=2, le=3)
    generator_version: SemVer
    max_changed_files: int = Field(ge=1, le=3)
    max_changed_lines: int = Field(ge=1, le=120)
    allow_test_changes: bool = False


class VerifyPatchData(WorkerInput):
    command_type: Literal[CommandType.VERIFY_PATCH] = CommandType.VERIFY_PATCH
    patch_candidate: ArtifactRef
    base_sha: GitSha
    test_plan: ArtifactRef
    baseline: ArtifactRef
    sandbox_profile: ShortText
    sandbox_image_digest: Annotated[str, Field(pattern=r"^sha256:[0-9a-f]{64}$")]


class AnalyzeChangesCommand(CommandEnvelope[AnalyzeChangesData]):
    pass


class ReviewContextCommand(CommandEnvelope[ReviewContextData]):
    pass


class JudgeIssuesCommand(CommandEnvelope[JudgeIssuesData]):
    pass


class BuildReportCommand(CommandEnvelope[BuildReportData]):
    pass


class SynthesizePatchCommand(CommandEnvelope[SynthesizePatchData]):
    pass


class VerifyPatchCommand(CommandEnvelope[VerifyPatchData]):
    pass


class WorkerStartedData(StrictModel):
    worker: WorkerKind
    worker_run_id: WorkerRunId
    command_type: CommandType
    attempt: int = Field(ge=1, le=100)
    lease_expires_at: UtcDatetime


class WorkerCompletedData(StrictModel):
    worker: WorkerKind
    worker_run_id: WorkerRunId
    outcome: Literal[WorkerOutcome.COMPLETED] = WorkerOutcome.COMPLETED
    output_artifact_refs: tuple[ArtifactRef, ...] = Field(min_length=1, max_length=128)


class WorkerPartiallyCompletedData(StrictModel):
    worker: WorkerKind
    worker_run_id: WorkerRunId
    outcome: Literal[WorkerOutcome.PARTIALLY_COMPLETED] = WorkerOutcome.PARTIALLY_COMPLETED
    output_artifact_refs: tuple[ArtifactRef, ...] = Field(min_length=1, max_length=128)
    reason: NonEmptyText


class WorkerFailedData(StrictModel):
    worker: WorkerKind
    worker_run_id: WorkerRunId
    outcome: Literal[WorkerOutcome.FAILED, WorkerOutcome.INCONCLUSIVE]
    error: ErrorDetail


class WorkerCancelledData(StrictModel):
    worker: WorkerKind
    worker_run_id: WorkerRunId
    outcome: Literal[WorkerOutcome.CANCELLED] = WorkerOutcome.CANCELLED
    reason: NonEmptyText


class WorkerStartedEvent(EventEnvelope[WorkerStartedData]):
    event_type: Literal[EventType.WORKER_STARTED_V1] = EventType.WORKER_STARTED_V1


class WorkerCompletedEvent(EventEnvelope[WorkerCompletedData]):
    event_type: Literal[EventType.WORKER_COMPLETED_V1] = EventType.WORKER_COMPLETED_V1


class WorkerPartiallyCompletedEvent(EventEnvelope[WorkerPartiallyCompletedData]):
    event_type: Literal[EventType.WORKER_PARTIALLY_COMPLETED_V1] = (
        EventType.WORKER_PARTIALLY_COMPLETED_V1
    )


class WorkerFailedEvent(EventEnvelope[WorkerFailedData]):
    event_type: Literal[EventType.WORKER_FAILED_V1] = EventType.WORKER_FAILED_V1


class WorkerCancelledEvent(EventEnvelope[WorkerCancelledData]):
    event_type: Literal[EventType.WORKER_CANCELLED_V1] = EventType.WORKER_CANCELLED_V1


Phase1WorkerCommand = (
    AnalyzeChangesCommand
    | ReviewContextCommand
    | JudgeIssuesCommand
    | SynthesizePatchCommand
    | VerifyPatchCommand
    | BuildReportCommand
)

Phase1WorkerEvent = Annotated[
    WorkerStartedEvent
    | WorkerCompletedEvent
    | WorkerPartiallyCompletedEvent
    | WorkerFailedEvent
    | WorkerCancelledEvent,
    Field(discriminator="event_type"),
]
