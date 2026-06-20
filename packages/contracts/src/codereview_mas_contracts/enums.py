"""Closed public enumerations."""

from enum import StrEnum


class Sensitivity(StrEnum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    SECRET = "secret"


class ArtifactKind(StrEnum):
    CODE_SNAPSHOT = "code_snapshot"
    CONTEXT_PACK = "context_pack"
    TOOL_OUTPUT = "tool_output"
    PATCH = "patch"
    VERIFICATION = "verification"
    REPORT = "report"


class TaskStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class IssueCategory(StrEnum):
    CORRECTNESS = "correctness"
    SECURITY = "security"
    PERFORMANCE = "performance"
    CONCURRENCY = "concurrency"
    RELIABILITY = "reliability"
    MAINTAINABILITY = "maintainability"


class Severity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class Novelty(StrEnum):
    INTRODUCED = "introduced"
    PRE_EXISTING = "pre_existing"
    UNKNOWN = "unknown"


class IssueStatus(StrEnum):
    HYPOTHESIS = "hypothesis"
    GROUNDED = "grounded"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    FIXED = "fixed"
    HUMAN_REVIEW = "human_review"


class EvidenceKind(StrEnum):
    CODE = "code"
    SYMBOL = "symbol"
    STATIC_ANALYSIS = "static_analysis"
    TEST_FAILURE = "test_failure"
    RUNTIME = "runtime"
    ADVISORY = "advisory"
    HUMAN_CONFIRMATION = "human_confirmation"


class CheckStatus(StrEnum):
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


class TestSemantic(StrEnum):
    FAIL_TO_PASS = "fail_to_pass"
    PASS_TO_PASS = "pass_to_pass"
    NEW_BEHAVIOR = "new_behavior"


class VerificationDecision(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    HUMAN_REVIEW = "human_review"
    BUDGET_EXHAUSTED = "budget_exhausted"


class PolicyDecisionKind(StrEnum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_APPROVAL = "require_approval"


class PatchCandidateStatus(StrEnum):
    PROPOSED = "proposed"
    VERIFICATION_PENDING = "verification_pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


class MemoryType(StrEnum):
    SEMANTIC_FACT = "semantic_fact"
    REPOSITORY_CONVENTION = "repository_convention"
    FAILURE_PATTERN = "failure_pattern"
    VERIFIED_DECISION = "verified_decision"


class MemoryFreshness(StrEnum):
    CURRENT = "current"
    STALE = "stale"
    INVALIDATED = "invalidated"
    CONFLICTED = "conflicted"


class ConflictStatus(StrEnum):
    OPEN = "open"
    RESOLVED = "resolved"


class EventType(StrEnum):
    TASK_CREATED_V1 = "codereview.task.created.v1"
    TASK_STARTED_V1 = "codereview.task.started.v1"
    TASK_WAITING_APPROVAL_V1 = "codereview.task.waiting-approval.v1"
    TASK_COMPLETED_V1 = "codereview.task.completed.v1"
    TASK_FAILED_V1 = "codereview.task.failed.v1"
    TASK_CANCELLATION_REQUESTED_V1 = "codereview.task.cancellation-requested.v1"
    TASK_CANCELLED_V1 = "codereview.task.cancelled.v1"
    WORKER_HEARTBEAT_RECORDED_V1 = "codereview.worker.heartbeat-recorded.v1"


class CommandType(StrEnum):
    START_REVIEW = "start_review"
    REQUEST_CANCELLATION = "request_cancellation"
