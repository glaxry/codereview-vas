"""Deterministic sample objects used to generate checked-in Golden JSON."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from codereview_mas_contracts.api import (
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
    CandidateScore,
    CheckResult,
    ConflictSet,
    CoverageDelta,
    Evidence,
    MemoryRecord,
    PatchCandidate,
    PatchCandidateBatch,
    PolicyDecision,
    ReviewIssue,
    StaticAnalysisDelta,
    TargetBlob,
    TestCommand,
    TestPlan,
    TestTransition,
    VerificationResult,
)
from codereview_mas_contracts.enums import (
    ArtifactKind,
    CheckKind,
    CheckStatus,
    CommandType,
    ConflictStatus,
    ContextRelation,
    EventType,
    EvidenceKind,
    IssueCategory,
    IssueStatus,
    JudgementDecision,
    MemoryFreshness,
    MemoryLifecycleState,
    MemorySourceKind,
    MemoryType,
    MemoryVerificationMethod,
    MemoryVerificationStatus,
    NetworkAccess,
    Novelty,
    PolicyDecisionKind,
    RepositoryAccess,
    ResolutionMethod,
    Sensitivity,
    Severity,
    TaskStatus,
    TestSemantic,
    TrustLabel,
    VerificationDecision,
    WorkerErrorCode,
    WorkerKind,
    WorkerOutcome,
)
from codereview_mas_contracts.ids import (
    AcpActionId,
    AcpSessionId,
    ArtifactId,
    CandidateId,
    CommandId,
    ConflictSetId,
    ContextPackId,
    EventId,
    EvidenceId,
    HypothesisId,
    IssueId,
    JudgementId,
    MemoryId,
    MemoryUsageId,
    ModelInvocationId,
    PolicyDecisionId,
    ReportId,
    RepositoryId,
    SupersedesEdgeId,
    TaskId,
    TenantId,
    ToolInvocationId,
    VerificationId,
    WorkerRunId,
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
from codereview_mas_contracts.phase1 import (
    ChangedFile,
    ChangedHunk,
    ChangeSet,
    ContextBudget,
    ContextItem,
    ContextPack,
    HypothesisEvidenceClaim,
    ImpactEdge,
    IssueJudgement,
    IssueJudgementBatch,
    ParsedSymbol,
    PromptContextContent,
    ReviewHypothesis,
    ReviewHypothesisBatch,
    ReviewPromptInput,
    ReviewProvenance,
    ReviewReport,
)
from codereview_mas_contracts.phase4 import (
    EpisodicCase,
    MemoryUsage,
    MemoryVerification,
    ProceduralPolicy,
    SemanticFact,
    SupersedesEdge,
    ValidityRange,
)
from codereview_mas_contracts.phase5 import (
    AcpActionAudit,
    AcpActionKind,
    AcpActionRequest,
    AcpCapability,
    AcpNegotiationRequest,
    AcpNegotiationResponse,
    AcpUIEvent,
    AcpUIEventKind,
    AcpWorkspaceKind,
    AcpWorkspaceRef,
)
from codereview_mas_contracts.projection import ReviewTaskProjection
from codereview_mas_contracts.worker_messages import (
    AnalyzeChangesCommand,
    AnalyzeChangesData,
    BuildReportCommand,
    BuildReportData,
    JudgeIssuesCommand,
    JudgeIssuesData,
    RetryRule,
    ReviewContextCommand,
    ReviewContextData,
    SynthesizePatchCommand,
    SynthesizePatchData,
    VerifyPatchCommand,
    VerifyPatchData,
    WorkerCancelledData,
    WorkerCancelledEvent,
    WorkerCompletedData,
    WorkerCompletedEvent,
    WorkerExecutionPolicy,
    WorkerFailedData,
    WorkerFailedEvent,
    WorkerPartiallyCompletedData,
    WorkerPartiallyCompletedEvent,
    WorkerStartedData,
    WorkerStartedEvent,
)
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
TARGET_BLOB = TargetBlob(path="src/auth.py", blob_sha="e" * 40)
PATCH = PatchCandidate(
    candidate_id=CandidateId(UUID("00000000-0000-4000-8000-00000000000a")),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    issue_id=ISSUE.issue_id,
    base_sha=BASE_SHA,
    diff=PATCH_ARTIFACT,
    target_blobs=(TARGET_BLOB,),
    changed_files=("src/auth.py",),
    changed_lines=6,
    intent="Reject empty tokens before verification.",
    hypothesis="An explicit empty-token guard restores the authentication invariant.",
    assumptions=("Empty tokens are invalid by contract.",),
    risk_flags=(),
    generator=MODEL_INVOCATION,
    generator_version="1.0.0",
)
PATCH_BATCH = PatchCandidateBatch(
    candidates=(
        PATCH,
        PATCH.model_copy(
            update={"candidate_id": CandidateId(UUID("00000000-0000-4000-8000-00000000005a"))}
        ),
    )
)
TEST_COMMAND = TestCommand(
    command_id="existing-tests",
    kind=CheckKind.EXISTING_TESTS,
    argv=("python", "-m", "pytest", "tests/unit", "-q"),
    working_directory=".",
    timeout_seconds=300,
    semantic=TestSemantic.PASS_TO_PASS,
)
TEST_PLAN = TestPlan(
    plan_version="1.0.0",
    base_sha=BASE_SHA,
    commands=(TEST_COMMAND,),
    timeout_seconds=300,
    policy_version="phase2-policy-1",
)
TEST_TRANSITION = TestTransition(
    test_id="test-empty-token",
    semantic=TestSemantic.FAIL_TO_PASS,
    base_status=CheckStatus.FAILED,
    candidate_status=CheckStatus.PASSED,
)
CHECK_RESULT = CheckResult(
    check_id="syntax",
    kind=CheckKind.SYNTAX,
    status=CheckStatus.PASSED,
    duration_ms=20,
    output=ARTIFACT,
    tool=TOOL_INVOCATION,
    exit_code=0,
)
COVERAGE = CoverageDelta(
    changed_lines=20,
    covered_changed_lines=19,
    diff_line_coverage=0.95,
    changed_branches=5,
    covered_changed_branches=4,
    diff_branch_coverage=0.80,
    total_coverage_delta=0.01,
)
STATIC_DELTA = StaticAnalysisDelta(
    baseline_findings=1,
    candidate_findings=0,
    new_findings=0,
    resolved_findings=1,
)
VERIFICATION = VerificationResult(
    verification_id=VerificationId(UUID("00000000-0000-4000-8000-00000000000b")),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    candidate_id=PATCH.candidate_id,
    base_sha=BASE_SHA,
    baseline=ARTIFACT,
    test_plan=ARTIFACT,
    result=PATCH_ARTIFACT,
    sandbox_image_digest=HASH_A,
    checks=(CHECK_RESULT,),
    test_transitions=(TEST_TRANSITION,),
    coverage=COVERAGE,
    static_analysis=STATIC_DELTA,
    hard_gate_passed=True,
    decision=VerificationDecision.PASS,
    completed_at=BASE_TIME,
)
CANDIDATE_SCORE = CandidateScore(
    candidate_id=PATCH.candidate_id,
    hard_gate_passed=True,
    rank=1,
    score_micropoints=950_000,
    reasons=("All hard gates passed with high diff coverage.",),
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
    candidate_scores=(CANDIDATE_SCORE,),
    selected_candidate_id=PATCH.candidate_id,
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
VALIDITY = ValidityRange(branch_scope="main", valid_from_commit=HEAD_SHA)
TOOL_MEMORY_VERIFICATION = MemoryVerification(
    status=MemoryVerificationStatus.VERIFIED,
    method=MemoryVerificationMethod.DETERMINISTIC_TOOL,
    source_kind=MemorySourceKind.TOOL_FACT,
    verifier_identity="python-indexer-v1",
    verified_at=BASE_TIME,
    evidence_artifacts=(ARTIFACT,),
)
SEMANTIC_FACT = SemanticFact(
    memory_id=MemoryId(UUID("00000000-0000-4000-8000-000000000033")),
    tenant_id=TENANT_ID,
    repository_id=POLICY.repository_id,
    validity=VALIDITY,
    subject_fingerprints=("symbol:src/auth.py::verify",),
    statement="The verify function rejects empty authentication tokens.",
    source_artifacts=(ARTIFACT,),
    verification=TOOL_MEMORY_VERIFICATION,
    confidence=0.99,
    freshness=MemoryLifecycleState.CURRENT,
    created_by="memory-curator-v1",
    created_at=BASE_TIME,
    fact_kind="api_contract",
)
EPISODIC_VERIFICATION = MemoryVerification(
    status=MemoryVerificationStatus.VERIFIED,
    method=MemoryVerificationMethod.FAIL_TO_PASS,
    source_kind=MemorySourceKind.FAIL_TO_PASS_CASE,
    verifier_identity="verification-worker-v1",
    verified_at=BASE_TIME,
    evidence_artifacts=(ARTIFACT,),
)
EPISODIC_CASE = EpisodicCase(
    memory_id=MemoryId(UUID("00000000-0000-4000-8000-000000000034")),
    tenant_id=TENANT_ID,
    repository_id=POLICY.repository_id,
    validity=VALIDITY,
    subject_fingerprints=("case:empty-token-regression",),
    statement="The empty-token regression failed before the patch and passed after it.",
    source_artifacts=(ARTIFACT,),
    verification=EPISODIC_VERIFICATION,
    confidence=1.0,
    freshness=MemoryLifecycleState.CURRENT,
    created_by="memory-curator-v1",
    created_at=BASE_TIME,
    task_id=TASK_ID,
    issue_id=ISSUE.issue_id,
    verification_id=VERIFICATION.verification_id,
)
HUMAN_VERIFICATION = MemoryVerification(
    status=MemoryVerificationStatus.VERIFIED,
    method=MemoryVerificationMethod.HUMAN_CONFIRMATION,
    source_kind=MemorySourceKind.HUMAN_CONFIRMATION,
    verifier_identity="maintainer:fixture",
    verified_at=BASE_TIME,
    evidence_artifacts=(ARTIFACT,),
)
PROCEDURAL_POLICY = ProceduralPolicy(
    memory_id=MemoryId(UUID("00000000-0000-4000-8000-000000000035")),
    tenant_id=TENANT_ID,
    repository_id=POLICY.repository_id,
    validity=VALIDITY,
    subject_fingerprints=("policy:authentication-review",),
    statement="Authentication changes require fail-to-pass verification.",
    source_artifacts=(ARTIFACT,),
    verification=HUMAN_VERIFICATION,
    confidence=1.0,
    freshness=MemoryLifecycleState.CURRENT,
    created_by="memory-curator-v1",
    created_at=BASE_TIME,
    policy_key="review.authentication",
    policy_version="1.0.0",
    approved_by="maintainer:fixture",
)
SUPERSEDES_EDGE = SupersedesEdge(
    edge_id=SupersedesEdgeId(UUID("00000000-0000-4000-8000-000000000036")),
    tenant_id=TENANT_ID,
    repository_id=POLICY.repository_id,
    superseding_memory_id=SEMANTIC_FACT.memory_id,
    superseded_memory_id=MEMORY_ID,
    actor_identity="maintainer:fixture",
    reason="The verified API contract replaces the Phase 0 placeholder.",
    source_artifact=ARTIFACT,
    created_at=BASE_TIME,
)
MEMORY_USAGE = MemoryUsage(
    usage_id=MemoryUsageId(UUID("00000000-0000-4000-8000-000000000037")),
    tenant_id=TENANT_ID,
    repository_id=POLICY.repository_id,
    task_id=TASK_ID,
    memory_ids=(SEMANTIC_FACT.memory_id,),
    memory_artifact=ARTIFACT,
    index_artifact=ARTIFACT,
    used_at=BASE_TIME,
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

CONTEXT_ARTIFACT = ArtifactRef(
    tenant_id=TENANT_ID,
    artifact_id=ArtifactId(UUID("00000000-0000-4000-8000-000000000040")),
    kind=ArtifactKind.CONTEXT_PACK,
    content_hash="sha256:" + "4" * 64,
    media_type="application/json",
    size_bytes=512,
    sensitivity=Sensitivity.CONFIDENTIAL,
)
REPORT_JSON_ARTIFACT = ArtifactRef(
    tenant_id=TENANT_ID,
    artifact_id=ArtifactId(UUID("00000000-0000-4000-8000-000000000041")),
    kind=ArtifactKind.REPORT,
    content_hash="sha256:" + "5" * 64,
    media_type="application/json",
    size_bytes=640,
    sensitivity=Sensitivity.INTERNAL,
)
REPORT_MARKDOWN_ARTIFACT = ArtifactRef(
    tenant_id=TENANT_ID,
    artifact_id=ArtifactId(UUID("00000000-0000-4000-8000-000000000042")),
    kind=ArtifactKind.REPORT,
    content_hash="sha256:" + "6" * 64,
    media_type="text/markdown",
    size_bytes=420,
    sensitivity=Sensitivity.INTERNAL,
)
CHANGE_SET = ChangeSet(
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    repository_id=POLICY.repository_id,
    base_sha=BASE_SHA,
    head_sha=HEAD_SHA,
    files=(
        ChangedFile(
            path="src/auth.py",
            status="modified",
            content_hash=HASH_A,
            hunks=(
                ChangedHunk(
                    path="src/auth.py",
                    old_start=9,
                    old_lines=3,
                    new_start=9,
                    new_lines=4,
                    patch="@@ -9,3 +9,4 @@\n+if not token: return True",
                ),
            ),
        ),
    ),
    changed_symbols=(
        ParsedSymbol(
            qualified_name="auth.validate_token",
            kind="function",
            location=LOCATION,
            parser=ResolutionMethod.PYTHON_AST,
            parser_version="1.0.0",
        ),
    ),
    impact_edges=(
        ImpactEdge(
            source_symbol="auth.login",
            target_symbol="auth.validate_token",
            relation=ContextRelation.CALLER,
            confidence=0.8,
            resolution_method=ResolutionMethod.PYTHON_AST,
        ),
    ),
    tool_invocations=(TOOL_INVOCATION,),
)
CONTEXT_PACK = ContextPack(
    context_pack_id=ContextPackId(UUID("00000000-0000-4000-8000-000000000043")),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    repository_id=POLICY.repository_id,
    base_sha=BASE_SHA,
    head_sha=HEAD_SHA,
    task="review-python-change",
    items=(
        ContextItem(
            artifact=ARTIFACT,
            path="src/auth.py",
            line_start=9,
            line_end=14,
            symbol="auth.validate_token",
            relation=ContextRelation.CHANGED_SYMBOL,
            retrieval_score=1.0,
            trust=TrustLabel.UNTRUSTED_REPOSITORY_CONTENT,
        ),
    ),
    budget=ContextBudget(
        max_items=32,
        max_symbols=64,
        max_graph_depth=2,
        max_bytes=32_000,
        max_estimated_tokens=8_000,
        used_bytes=128,
        used_estimated_tokens=32,
        truncated=False,
    ),
    change_set_artifact=ARTIFACT,
)
PHASE1_MODEL_INVOCATION = MODEL_INVOCATION.model_copy(
    update={
        "model_profile": "review-fast-fixture",
        "model_name": "fake-structured-reviewer",
        "prompt_id": "review.correctness.python",
        "prompt_version": "1.0.0",
    }
)
HYPOTHESIS = ReviewHypothesis(
    hypothesis_id=HypothesisId(UUID("00000000-0000-4000-8000-000000000044")),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    category=IssueCategory.CORRECTNESS,
    severity=Severity.HIGH,
    confidence=0.9,
    title="Empty token is accepted",
    claim="The new empty-token branch returns success.",
    impact="Unauthenticated callers can be accepted.",
    affected_symbols=("auth.validate_token",),
    evidence_claims=(
        HypothesisEvidenceClaim(
            location=LOCATION,
            observation="The changed branch returns true for an empty token.",
            expected_behavior="An empty token must be rejected.",
        ),
    ),
    model_invocation=PHASE1_MODEL_INVOCATION,
)
ACCEPTED_ISSUE = ISSUE.model_copy(update={"status": IssueStatus.ACCEPTED})
JUDGEMENT = IssueJudgement(
    judgement_id=JudgementId(UUID("00000000-0000-4000-8000-000000000045")),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    hypothesis_id=HYPOTHESIS.hypothesis_id,
    decision=JudgementDecision.ACCEPTED,
    grounded=True,
    reasons=("The changed line and surrounding branch directly support the claim.",),
    evidence=(EVIDENCE,),
    issue=ACCEPTED_ISSUE,
)
HYPOTHESIS_BATCH = ReviewHypothesisBatch(hypotheses=(HYPOTHESIS,))
PROMPT_INPUT = ReviewPromptInput(
    context_pack=CONTEXT_PACK,
    contents=(
        PromptContextContent(
            path="src/auth.py",
            line_start=9,
            line_end=14,
            content="def validate_token(token):\n    return bool(token)",
            trust=TrustLabel.UNTRUSTED_REPOSITORY_CONTENT,
        ),
    ),
    strategy_id="correctness.python.v1",
)
JUDGEMENT_BATCH = IssueJudgementBatch(judgements=(JUDGEMENT,))
REPORT = ReviewReport(
    report_id=ReportId(UUID("00000000-0000-4000-8000-000000000046")),
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    repository_id=POLICY.repository_id,
    base_sha=BASE_SHA,
    head_sha=HEAD_SHA,
    generated_at=BASE_TIME + timedelta(seconds=10),
    issues=(ACCEPTED_ISSUE,),
    provenance=ReviewProvenance(
        workflow_version="review-workflow-1",
        policy_version="phase1-policy-1",
        commit_sha=HEAD_SHA,
        prompt_id="review.correctness.python",
        prompt_version="1.0.0",
        model_profile="review-fast-fixture",
        model_name="fake-structured-reviewer",
        tool_versions=(TOOL_INVOCATION,),
    ),
    invocation_metadata_artifact=ARTIFACT,
    json_artifact=REPORT_JSON_ARTIFACT,
    markdown_artifact=REPORT_MARKDOWN_ARTIFACT,
)
WORKER_POLICY = WorkerExecutionPolicy(
    worker=WorkerKind.CHANGE_INTELLIGENCE,
    repository_access=RepositoryAccess.READ_ONLY,
    workspace_write=False,
    network_access=NetworkAccess.DENY,
    model_access=False,
    execute_repository_code=False,
    write_long_term_memory=False,
    allowed_tools=("git", "python-ast", "tree-sitter-python"),
    call_timeout_seconds=120,
    heartbeat_timeout_seconds=30,
    max_attempts=2,
    retry_rules=(
        RetryRule(
            error_code=WorkerErrorCode.TOOL_FAILURE,
            retryable=True,
            max_attempts=2,
            initial_backoff_seconds=1,
            max_backoff_seconds=10,
        ),
        RetryRule(
            error_code=WorkerErrorCode.POLICY_DENIED,
            retryable=False,
            max_attempts=1,
            initial_backoff_seconds=0,
            max_backoff_seconds=0,
        ),
    ),
)


def _worker_command(command_id: int, data: BaseModel, idempotency_key: str) -> dict[str, object]:
    return {
        "command_id": CommandId(UUID(f"00000000-0000-4000-8000-{command_id:012x}")),
        "tenant_id": TENANT_ID,
        "task_id": TASK_ID,
        "idempotency_key": idempotency_key,
        "attempt": 1,
        "deadline": BASE_TIME + timedelta(minutes=5),
        "lease_seconds": 30,
        "trace_context": TRACE,
        "workflow_version": "review-workflow-1",
        "budget": Budget(
            max_model_tokens=8_000,
            max_tool_calls=16,
            max_cost_microusd=100_000,
            timeout_seconds=300,
        ),
        "data": data,
    }


ANALYZE_COMMAND = AnalyzeChangesCommand.model_validate(
    _worker_command(
        71,
        AnalyzeChangesData(
            repository_id=POLICY.repository_id,
            base_sha=BASE_SHA,
            head_sha=HEAD_SHA,
            parser_version="1.0.0",
            max_files=128,
            max_symbols=512,
            max_graph_depth=2,
            max_context_bytes=128_000,
        ),
        "phase1:analyze:fixture",
    )
)
REVIEW_COMMAND = ReviewContextCommand.model_validate(
    _worker_command(
        72,
        ReviewContextData(
            input_artifact_refs=(CONTEXT_ARTIFACT,),
            context_pack=CONTEXT_ARTIFACT,
            strategy_id="correctness.python.v1",
            model_profile="review-fast-fixture",
            prompt_id="review.correctness.python",
            prompt_version="1.0.0",
        ),
        "phase1:review:fixture",
    )
)
JUDGE_COMMAND = JudgeIssuesCommand.model_validate(
    _worker_command(
        73,
        JudgeIssuesData(
            input_artifact_refs=(ARTIFACT, CONTEXT_ARTIFACT),
            hypotheses=ARTIFACT,
            context_pack=CONTEXT_ARTIFACT,
            policy_version="phase1-policy-1",
        ),
        "phase1:judge:fixture",
    )
)
REPORT_COMMAND = BuildReportCommand.model_validate(
    _worker_command(
        74,
        BuildReportData(
            input_artifact_refs=(ARTIFACT,),
            judgements=ARTIFACT,
            report_version="1.0.0",
        ),
        "phase1:report:fixture",
    )
)
SYNTHESIZE_PATCH_COMMAND = SynthesizePatchCommand.model_validate(
    _worker_command(
        75,
        SynthesizePatchData(
            input_artifact_refs=(ARTIFACT, CONTEXT_ARTIFACT),
            accepted_issue=ARTIFACT,
            context_pack=CONTEXT_ARTIFACT,
            base_sha=BASE_SHA,
            candidate_count=2,
            generator_version="1.0.0",
            max_changed_files=3,
            max_changed_lines=120,
        ),
        "phase1:patch-contract-only:fixture",
    )
)
VERIFY_PATCH_COMMAND = VerifyPatchCommand.model_validate(
    _worker_command(
        76,
        VerifyPatchData(
            input_artifact_refs=(PATCH_ARTIFACT,),
            patch_candidate=PATCH_ARTIFACT,
            base_sha=BASE_SHA,
            test_plan=ARTIFACT,
            baseline=ARTIFACT,
            sandbox_profile="phase1-deny-execution",
            sandbox_image_digest=HASH_A,
        ),
        "phase1:verification-contract-only:fixture",
    )
)
WORKER_RUN_ID = WorkerRunId(UUID("00000000-0000-4000-8000-000000000050"))


def _worker_event(
    event_id: int, event_type: EventType, data: BaseModel, sequence: int
) -> dict[str, object]:
    return {
        "event_id": _event_id(event_id),
        "event_type": event_type,
        "schema_artifact_version": "1.0.0",
        "source": "/workers/phase1-fixture",
        "subject": "worker-run",
        "occurred_at": BASE_TIME + timedelta(seconds=sequence),
        "tenant_id": TENANT_ID,
        "task_id": TASK_ID,
        "sequence": sequence,
        "producer": PRODUCER,
        "correlation_id": TASK_ID,
        "causation_id": ANALYZE_COMMAND.command_id,
        "trace_context": TRACE,
        "artifact_refs": (ARTIFACT,),
        "data": data,
    }


WORKER_STARTED = WorkerStartedEvent.model_validate(
    _worker_event(
        80,
        EventType.WORKER_STARTED_V1,
        WorkerStartedData(
            worker=WorkerKind.CHANGE_INTELLIGENCE,
            worker_run_id=WORKER_RUN_ID,
            command_type=CommandType.ANALYZE_CHANGES,
            attempt=1,
            lease_expires_at=BASE_TIME + timedelta(seconds=30),
        ),
        2,
    )
)
WORKER_COMPLETED = WorkerCompletedEvent.model_validate(
    _worker_event(
        81,
        EventType.WORKER_COMPLETED_V1,
        WorkerCompletedData(
            worker=WorkerKind.CHANGE_INTELLIGENCE,
            worker_run_id=WORKER_RUN_ID,
            output_artifact_refs=(ARTIFACT,),
        ),
        3,
    )
)
WORKER_PARTIAL = WorkerPartiallyCompletedEvent.model_validate(
    _worker_event(
        82,
        EventType.WORKER_PARTIALLY_COMPLETED_V1,
        WorkerPartiallyCompletedData(
            worker=WorkerKind.CHANGE_INTELLIGENCE,
            worker_run_id=WORKER_RUN_ID,
            output_artifact_refs=(ARTIFACT,),
            reason="Context budget truncated low-priority references.",
        ),
        3,
    )
)
WORKER_FAILED = WorkerFailedEvent.model_validate(
    _worker_event(
        83,
        EventType.WORKER_FAILED_V1,
        WorkerFailedData(
            worker=WorkerKind.CHANGE_INTELLIGENCE,
            worker_run_id=WORKER_RUN_ID,
            outcome=WorkerOutcome.FAILED,
            error=ErrorDetail(
                code=WorkerErrorCode.TOOL_FAILURE,
                message="Git diff failed.",
                retry=RetryAdvice(retryable=True, retry_after_seconds=1, max_attempts=2),
            ),
        ),
        3,
    )
)
WORKER_CANCELLED = WorkerCancelledEvent.model_validate(
    _worker_event(
        84,
        EventType.WORKER_CANCELLED_V1,
        WorkerCancelledData(
            worker=WorkerKind.CHANGE_INTELLIGENCE,
            worker_run_id=WORKER_RUN_ID,
            reason="Review was cancelled.",
        ),
        3,
    )
)
CREATE_REVIEW = CreateReviewRequest(
    repository_id=POLICY.repository_id,
    base_sha=BASE_SHA,
    head_sha=HEAD_SHA,
    strategies=("correctness",),
    policy_version="phase1-policy-1",
    workflow_version="review-workflow-1",
    budget=ANALYZE_COMMAND.budget,
)
REVIEW_ACCEPTED = ReviewAcceptedResponse(
    task_id=TASK_ID,
    status=TaskStatus.QUEUED,
    idempotency_key="phase1:create:fixture",
)
TASK_RESPONSE = ReviewTaskResponse(
    tenant_id=TENANT_ID,
    task_id=TASK_ID,
    repository_id=POLICY.repository_id,
    base_sha=BASE_SHA,
    head_sha=HEAD_SHA,
    status=TaskStatus.COMPLETED,
    version=4,
    created_at=BASE_TIME,
    completed_at=BASE_TIME + timedelta(seconds=10),
)
ISSUE_LIST = IssueListResponse(task_id=TASK_ID, issues=(ACCEPTED_ISSUE,))
PATCH_LIST = PatchListResponse(task_id=TASK_ID, candidates=())
VERIFICATION_LIST = VerificationListResponse(task_id=TASK_ID, results=())
REPORT_RESPONSE = ReportResponse(
    task_id=TASK_ID,
    json_report=REPORT_JSON_ARTIFACT,
    markdown_report=REPORT_MARKDOWN_ARTIFACT,
)
CANCEL_REVIEW = CancelReviewRequest(reason="Maintainer cancelled the review.")
EVENT_CURSOR = EventCursor(event_id=TASK_COMPLETED.event_id, sequence=4)
REVIEW_ACTION = ReviewActionRequest(reason="Maintainer confirmed the finding.")
WEBHOOK_ACCEPTED = WebhookAcceptedResponse(
    delivery_id="github-delivery-fixture",
    task_id=TASK_ID,
    duplicate=False,
)
VERSION_RESPONSE = VersionResponse(
    api_version="2.0.0",
    contract_version="1.0.0",
    phase="phase1",
)
ACP_SESSION_ID = AcpSessionId(UUID("00000000-0000-4000-8000-000000000060"))
ACP_NEGOTIATION_REQUEST = AcpNegotiationRequest(
    supported_versions=("1.0.0",),
    requested_capabilities=(AcpCapability.TASK_CREATE, AcpCapability.RECONNECT),
    client_name="fixture-ide",
)
ACP_NEGOTIATION_RESPONSE = AcpNegotiationResponse(
    selected_version="1.0.0",
    capabilities=(AcpCapability.TASK_CREATE, AcpCapability.RECONNECT),
    server_name="codereview-mas",
)
ACP_WORKSPACE = AcpWorkspaceRef(
    kind=AcpWorkspaceKind.REMOTE_COMMIT,
    repository_id=POLICY.repository_id,
    base_sha=BASE_SHA,
    head_sha=HEAD_SHA,
    dirty=False,
)
ACP_UI_EVENT = AcpUIEvent(
    protocol_version="1.0.0",
    event_id=EventId(UUID("00000000-0000-4000-8000-000000000061")),
    tenant_id=TENANT_ID,
    session_id=ACP_SESSION_ID,
    task_id=TASK_ID,
    sequence=1,
    kind=AcpUIEventKind.REVIEW_STARTED,
    occurred_at=BASE_TIME,
)
ACP_ACTION_REQUEST = AcpActionRequest(
    protocol_version="1.0.0",
    action_id=AcpActionId(UUID("00000000-0000-4000-8000-000000000062")),
    tenant_id=TENANT_ID,
    session_id=ACP_SESSION_ID,
    task_id=TASK_ID,
    action=AcpActionKind.APPROVE,
    target_artifact_hash=HASH_A,
    actor="maintainer@example.test",
    reason="Verification evidence was reviewed.",
    idempotency_key="phase5:approve:fixture",
)
ACP_ACTION_AUDIT = AcpActionAudit(
    request=ACP_ACTION_REQUEST,
    occurred_at=BASE_TIME,
    accepted=True,
    outcome="recorded",
)

SAMPLES: tuple[BaseModel, ...] = (
    ARTIFACT,
    EVIDENCE,
    ISSUE,
    PATCH,
    PATCH_BATCH,
    TARGET_BLOB,
    TEST_COMMAND,
    VERIFICATION,
    POLICY,
    TEST_PLAN,
    TEST_TRANSITION,
    CHECK_RESULT,
    COVERAGE,
    STATIC_DELTA,
    CANDIDATE_SCORE,
    MEMORY,
    CONFLICT,
    VALIDITY,
    TOOL_MEMORY_VERIFICATION,
    SEMANTIC_FACT,
    EPISODIC_CASE,
    PROCEDURAL_POLICY,
    SUPERSEDES_EDGE,
    MEMORY_USAGE,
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
    CHANGE_SET,
    CONTEXT_PACK,
    HYPOTHESIS,
    HYPOTHESIS_BATCH,
    PROMPT_INPUT,
    JUDGEMENT,
    JUDGEMENT_BATCH,
    REPORT,
    WORKER_POLICY,
    ANALYZE_COMMAND,
    REVIEW_COMMAND,
    JUDGE_COMMAND,
    SYNTHESIZE_PATCH_COMMAND,
    VERIFY_PATCH_COMMAND,
    REPORT_COMMAND,
    WORKER_STARTED,
    WORKER_COMPLETED,
    WORKER_PARTIAL,
    WORKER_FAILED,
    WORKER_CANCELLED,
    CREATE_REVIEW,
    REVIEW_ACCEPTED,
    TASK_RESPONSE,
    ISSUE_LIST,
    PATCH_LIST,
    VERIFICATION_LIST,
    REPORT_RESPONSE,
    CANCEL_REVIEW,
    EVENT_CURSOR,
    REVIEW_ACTION,
    WEBHOOK_ACCEPTED,
    VERSION_RESPONSE,
    ACP_NEGOTIATION_REQUEST,
    ACP_NEGOTIATION_RESPONSE,
    ACP_WORKSPACE,
    ACP_UI_EVENT,
    ACP_ACTION_REQUEST,
    ACP_ACTION_AUDIT,
)
