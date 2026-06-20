"""Deterministic sample objects used to generate checked-in Golden JSON."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from codereview_mas_contracts.common import (
    ArtifactRef,
    Budget,
    CodeLocation,
    ErrorDetail,
    ModelInvocationRef,
    ProducerMetadata,
    RetryAdvice,
    ToolInvocationRef,
    TraceContext,
)
from codereview_mas_contracts.domain import (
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
from codereview_mas_contracts.enums import (
    ArtifactKind,
    CheckStatus,
    ConflictStatus,
    EvidenceKind,
    IssueCategory,
    IssueStatus,
    MemoryFreshness,
    MemoryType,
    Novelty,
    PolicyDecisionKind,
    Sensitivity,
    Severity,
    TestSemantic,
    VerificationDecision,
)
from codereview_mas_contracts.ids import (
    ArtifactId,
    CandidateId,
    CommandId,
    ConflictSetId,
    EventId,
    EvidenceId,
    IssueId,
    MemoryId,
    ModelInvocationId,
    PolicyDecisionId,
    RepositoryId,
    TaskId,
    TenantId,
    ToolInvocationId,
    VerificationId,
)
from codereview_mas_contracts.messages import (
    RequestCancellationCommand,
    RequestCancellationData,
    StartReviewCommand,
    StartReviewData,
    TaskCancellationRequestedData,
    TaskCancellationRequestedEvent,
    TaskCancelledData,
    TaskCancelledEvent,
    TaskCompletedData,
    TaskCompletedEvent,
    TaskCreatedData,
    TaskCreatedEvent,
    TaskFailedData,
    TaskFailedEvent,
    TaskStartedData,
    TaskStartedEvent,
    TaskWaitingApprovalData,
    TaskWaitingApprovalEvent,
    WorkerHeartbeatRecordedData,
    WorkerHeartbeatRecordedEvent,
)
from codereview_mas_contracts.projection import ReviewTaskProjection
from pydantic import BaseModel

TENANT_ID = TenantId(UUID("00000000-0000-4000-8000-000000000001"))
TASK_ID = TaskId(UUID("00000000-0000-4000-8000-000000000002"))
COMMAND_ID = CommandId(UUID("00000000-0000-4000-8000-000000000003"))
BASE_TIME = datetime(2026, 6, 20, 8, 0, tzinfo=UTC)
HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64
BASE_SHA = "c" * 40
HEAD_SHA = "d" * 40
TRACE = TraceContext(traceparent="00-" + "1" * 32 + "-" + "2" * 16 + "-01")
PRODUCER = ProducerMetadata(name="phase0-fixture", version="1.0.0", instance_id="fixture-01")

ARTIFACT = ArtifactRef(
    tenant_id=TENANT_ID,
    artifact_id=ArtifactId(UUID("00000000-0000-4000-8000-000000000004")),
    kind=ArtifactKind.TOOL_OUTPUT,
    content_hash=HASH_A,
    media_type="application/json",
    size_bytes=128,
    sensitivity=Sensitivity.INTERNAL,
)
PATCH_ARTIFACT = ArtifactRef(
    tenant_id=TENANT_ID,
    artifact_id=ArtifactId(UUID("00000000-0000-4000-8000-000000000005")),
    kind=ArtifactKind.PATCH,
    content_hash=HASH_B,
    media_type="text/x-diff",
    size_bytes=256,
    sensitivity=Sensitivity.INTERNAL,
)
LOCATION = CodeLocation(path="src/auth.py", start_line=10, end_line=12, content_hash=HASH_A)
EVIDENCE = Evidence(
    evidence_id=EvidenceId(UUID("00000000-0000-4000-8000-000000000006")),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    kind=EvidenceKind.STATIC_ANALYSIS,
    summary="Static analyzer confirms an empty-token branch.",
    artifact=ARTIFACT,
    location=LOCATION,
    strength=0.95,
)
MODEL_INVOCATION = ModelInvocationRef(
    invocation_id=ModelInvocationId(UUID("00000000-0000-4000-8000-000000000007")),
    model_profile="fixture-profile",
    model_name="fixture-model",
    prompt_id="phase0.fixture",
    prompt_version="1.0.0",
)
TOOL_INVOCATION = ToolInvocationRef(
    invocation_id=ToolInvocationId(UUID("00000000-0000-4000-8000-000000000008")),
    tool_name="fixture-analyzer",
    tool_version="1.0.0",
)
ISSUE = ReviewIssue(
    issue_id=IssueId(UUID("00000000-0000-4000-8000-000000000009")),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    fingerprint=HASH_B,
    category=IssueCategory.SECURITY,
    severity=Severity.HIGH,
    confidence=0.95,
    novelty=Novelty.INTRODUCED,
    title="Empty token bypasses validation",
    claim="An empty token reaches the signature verifier.",
    location=LOCATION,
    affected_symbols=("auth.validate_token",),
    evidence=(EVIDENCE,),
    impact="An unauthenticated request may be accepted.",
    proposed_fix_intent="Reject empty tokens before signature verification.",
    detector_versions=(TOOL_INVOCATION,),
    status=IssueStatus.GROUNDED,
)
PATCH = PatchCandidate(
    candidate_id=CandidateId(UUID("00000000-0000-4000-8000-00000000000a")),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    issue_id=ISSUE.issue_id,
    base_sha=BASE_SHA,
    diff=PATCH_ARTIFACT,
    changed_files=("src/auth.py",),
    changed_lines=6,
    intent="Reject empty tokens before verification.",
    assumptions=("Empty tokens are invalid by contract.",),
    risk_flags=(),
    generator=MODEL_INVOCATION,
)
TEST_PLAN = TestPlan(commands=("python -m pytest tests/unit -q",), timeout_seconds=300)
TEST_TRANSITION = TestTransition(
    test_id="test-empty-token",
    semantic=TestSemantic.FAIL_TO_PASS,
    base_status=CheckStatus.FAILED,
    candidate_status=CheckStatus.PASSED,
)
CHECK_RESULT = CheckResult(
    check_id="syntax",
    status=CheckStatus.PASSED,
    duration_ms=20,
    output=ARTIFACT,
)
COVERAGE = CoverageDelta(
    diff_line_coverage=0.95,
    diff_branch_coverage=0.80,
    total_coverage_delta=0.01,
)
VERIFICATION = VerificationResult(
    verification_id=VerificationId(UUID("00000000-0000-4000-8000-00000000000b")),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    candidate_id=PATCH.candidate_id,
    base_sha=BASE_SHA,
    baseline=ARTIFACT,
    result=PATCH_ARTIFACT,
    checks=(CHECK_RESULT,),
    test_transitions=(TEST_TRANSITION,),
    coverage=COVERAGE,
    hard_gate_passed=True,
    decision=VerificationDecision.PASS,
    completed_at=BASE_TIME,
)
POLICY = PolicyDecision(
    decision_id=PolicyDecisionId(UUID("00000000-0000-4000-8000-00000000000c")),
    tenant_id=TENANT_ID,
    repository_id=RepositoryId(UUID("00000000-0000-4000-8000-00000000000d")),
    task_id=TASK_ID,
    decision=PolicyDecisionKind.ALLOW,
    policy_version="phase0-policy-1",
    reasons=("All deterministic checks passed.",),
    verification_ids=(VERIFICATION.verification_id,),
)
MEMORY_ID = MemoryId(UUID("00000000-0000-4000-8000-000000000030"))
RELATED_MEMORY_ID = MemoryId(UUID("00000000-0000-4000-8000-000000000031"))
MEMORY = MemoryRecord(
    memory_id=MEMORY_ID,
    tenant_id=TENANT_ID,
    repository_id=POLICY.repository_id,
    memory_type=MemoryType.SEMANTIC_FACT,
    statement="Empty authentication tokens are invalid for this repository.",
    valid_from_sha=HEAD_SHA,
    subject_fingerprints=(HASH_A,),
    confidence=0.99,
    freshness=MemoryFreshness.CURRENT,
    source_artifacts=(ARTIFACT,),
    created_at=BASE_TIME,
)
CONFLICT = ConflictSet(
    conflict_set_id=ConflictSetId(UUID("00000000-0000-4000-8000-000000000032")),
    tenant_id=TENANT_ID,
    repository_id=POLICY.repository_id,
    subject_fingerprint=HASH_A,
    memory_ids=(MEMORY_ID, RELATED_MEMORY_ID),
    status=ConflictStatus.OPEN,
)
START_COMMAND = StartReviewCommand(
    command_id=COMMAND_ID,
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    idempotency_key="fixture:start:0001",
    attempt=1,
    deadline=BASE_TIME + timedelta(minutes=10),
    lease_seconds=60,
    trace_context=TRACE,
    workflow_version="review-workflow-1",
    budget=Budget(
        max_model_tokens=0,
        max_tool_calls=0,
        max_cost_microusd=0,
        timeout_seconds=600,
    ),
    data=StartReviewData(base_sha=BASE_SHA, head_sha=HEAD_SHA),
)
CANCEL_COMMAND = RequestCancellationCommand(
    command_id=CommandId(UUID("00000000-0000-4000-8000-00000000000e")),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    idempotency_key="fixture:cancel:01",
    attempt=1,
    deadline=BASE_TIME + timedelta(minutes=10),
    lease_seconds=60,
    trace_context=TRACE,
    workflow_version="review-workflow-1",
    budget=Budget(
        max_model_tokens=0,
        max_tool_calls=0,
        max_cost_microusd=0,
        timeout_seconds=600,
    ),
    data=RequestCancellationData(reason="Maintainer cancelled the task."),
)


def _event_id(number: int) -> EventId:
    return EventId(UUID(f"00000000-0000-4000-8000-{number:012x}"))


TASK_CREATED = TaskCreatedEvent(
    event_id=_event_id(20),
    schema_artifact_version="1.0.0",
    source="/phase0/fixture",
    subject="task-lifecycle",
    occurred_at=BASE_TIME,
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    sequence=1,
    producer=PRODUCER,
    correlation_id=TASK_ID,
    causation_id=COMMAND_ID,
    trace_context=TRACE,
    data=TaskCreatedData(),
)
TASK_STARTED = TaskStartedEvent(
    event_id=_event_id(21),
    schema_artifact_version="1.0.0",
    source="/phase0/fixture",
    subject="task-lifecycle",
    occurred_at=BASE_TIME + timedelta(seconds=1),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    sequence=2,
    producer=PRODUCER,
    correlation_id=TASK_ID,
    causation_id=TASK_CREATED.event_id,
    trace_context=TRACE,
    data=TaskStartedData(),
)
TASK_WAITING = TaskWaitingApprovalEvent(
    event_id=_event_id(22),
    schema_artifact_version="1.0.0",
    source="/phase0/fixture",
    subject="task-lifecycle",
    occurred_at=BASE_TIME + timedelta(seconds=2),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    sequence=3,
    producer=PRODUCER,
    correlation_id=TASK_ID,
    causation_id=TASK_STARTED.event_id,
    trace_context=TRACE,
    data=TaskWaitingApprovalData(reason="Human approval is required."),
)
TASK_COMPLETED = TaskCompletedEvent(
    event_id=_event_id(23),
    schema_artifact_version="1.0.0",
    source="/phase0/fixture",
    subject="task-lifecycle",
    occurred_at=BASE_TIME + timedelta(seconds=3),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    sequence=4,
    producer=PRODUCER,
    correlation_id=TASK_ID,
    causation_id=TASK_WAITING.event_id,
    trace_context=TRACE,
    artifact_refs=(ARTIFACT,),
    data=TaskCompletedData(final_artifact=ARTIFACT),
)
TASK_FAILED = TaskFailedEvent(
    event_id=_event_id(24),
    schema_artifact_version="1.0.0",
    source="/phase0/fixture",
    subject="task-lifecycle",
    occurred_at=BASE_TIME + timedelta(seconds=3),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    sequence=3,
    producer=PRODUCER,
    correlation_id=TASK_ID,
    causation_id=TASK_STARTED.event_id,
    trace_context=TRACE,
    data=TaskFailedData(
        error=ErrorDetail(
            code="PHASE0_FAILURE",
            message="Fixture failure.",
            retry=RetryAdvice(retryable=False, max_attempts=1),
        )
    ),
)
CANCELLATION_REQUESTED = TaskCancellationRequestedEvent(
    event_id=_event_id(25),
    schema_artifact_version="1.0.0",
    source="/phase0/fixture",
    subject="task-lifecycle",
    occurred_at=BASE_TIME + timedelta(seconds=2),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    sequence=3,
    producer=PRODUCER,
    correlation_id=TASK_ID,
    causation_id=CANCEL_COMMAND.command_id,
    trace_context=TRACE,
    data=TaskCancellationRequestedData(reason="Maintainer requested cancellation."),
)
TASK_CANCELLED = TaskCancelledEvent(
    event_id=_event_id(26),
    schema_artifact_version="1.0.0",
    source="/phase0/fixture",
    subject="task-lifecycle",
    occurred_at=BASE_TIME + timedelta(seconds=3),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    sequence=4,
    producer=PRODUCER,
    correlation_id=TASK_ID,
    causation_id=CANCELLATION_REQUESTED.event_id,
    trace_context=TRACE,
    data=TaskCancelledData(reason="Cancellation completed."),
)
HEARTBEAT = WorkerHeartbeatRecordedEvent(
    event_id=_event_id(27),
    schema_artifact_version="1.0.0",
    source="/phase0/fixture",
    subject="worker-lease",
    occurred_at=BASE_TIME + timedelta(seconds=2),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    sequence=3,
    producer=PRODUCER,
    correlation_id=TASK_ID,
    causation_id=TASK_STARTED.event_id,
    trace_context=TRACE,
    data=WorkerHeartbeatRecordedData(
        worker_id="worker-fixture-01", lease_expires_at=BASE_TIME + timedelta(minutes=1)
    ),
)
PROJECTION = ReviewTaskProjection(
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    version=TASK_COMPLETED.sequence,
    status=TASK_COMPLETED.data.status,
    artifact_refs=(ARTIFACT,),
    last_event_id=TASK_COMPLETED.event_id,
)

SAMPLES: tuple[BaseModel, ...] = (
    ARTIFACT,
    EVIDENCE,
    ISSUE,
    PATCH,
    VERIFICATION,
    POLICY,
    TEST_PLAN,
    TEST_TRANSITION,
    CHECK_RESULT,
    COVERAGE,
    MEMORY,
    CONFLICT,
    START_COMMAND,
    CANCEL_COMMAND,
    TASK_CREATED,
    TASK_STARTED,
    TASK_WAITING,
    TASK_COMPLETED,
    TASK_FAILED,
    CANCELLATION_REQUESTED,
    TASK_CANCELLED,
    HEARTBEAT,
    PROJECTION,
)
