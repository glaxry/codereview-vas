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


class WorkerKind(StrEnum):
    CHANGE_INTELLIGENCE = "change_intelligence"
    REVIEW = "review"
    ISSUE_JUDGE = "issue_judge"
    PATCH_SYNTHESIS = "patch_synthesis"
    VERIFICATION = "verification"
    REPORT = "report"


class RepositoryAccess(StrEnum):
    NONE = "none"
    READ_ONLY = "read_only"
    ARTIFACT_ONLY = "artifact_only"


class NetworkAccess(StrEnum):
    DENY = "deny"
    ALLOWLIST = "allowlist"


class WorkerErrorCode(StrEnum):
    INVALID_INPUT = "WORKER_INVALID_INPUT"
    POLICY_DENIED = "WORKER_POLICY_DENIED"
    DEADLINE_EXCEEDED = "WORKER_DEADLINE_EXCEEDED"
    HEARTBEAT_EXPIRED = "WORKER_HEARTBEAT_EXPIRED"
    CANCELLED = "WORKER_CANCELLED"
    RESOURCE_EXHAUSTED = "WORKER_RESOURCE_EXHAUSTED"
    TOOL_FAILURE = "WORKER_TOOL_FAILURE"
    MODEL_FAILURE = "WORKER_MODEL_FAILURE"
    OUTPUT_SCHEMA_INVALID = "WORKER_OUTPUT_SCHEMA_INVALID"
    ARTIFACT_NOT_FOUND = "WORKER_ARTIFACT_NOT_FOUND"
    LATE_RESULT = "WORKER_LATE_RESULT"


class WorkerOutcome(StrEnum):
    COMPLETED = "completed"
    PARTIALLY_COMPLETED = "partially_completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    INCONCLUSIVE = "inconclusive"


class TrustLabel(StrEnum):
    TRUSTED_TOOL_FACT = "trusted_tool_fact"
    UNTRUSTED_REPOSITORY_CONTENT = "untrusted_repository_content"
    UNTRUSTED_USER_TEXT = "untrusted_user_text"


class ContextRelation(StrEnum):
    CHANGED_HUNK = "changed_hunk"
    CHANGED_SYMBOL = "changed_symbol"
    CALLER = "caller"
    CALLEE = "callee"
    REFERENCE = "reference"


class ResolutionMethod(StrEnum):
    PYTHON_AST = "python_ast"
    TREE_SITTER = "tree_sitter"
    LEXICAL = "lexical"


class JudgementDecision(StrEnum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    INCONCLUSIVE = "inconclusive"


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
    SUSPECTED_FLAKY = "suspected_flaky"


class CheckKind(StrEnum):
    PATCH_APPLY = "patch_apply"
    SYNTAX = "syntax"
    BUILD = "build"
    STATIC_ANALYSIS = "static_analysis"
    EXISTING_TESTS = "existing_tests"
    REGRESSION_TESTS = "regression_tests"
    COVERAGE = "coverage"
    DIFF_COVERAGE = "diff_coverage"
    DEPENDENCY_SCAN = "dependency_scan"
    SECRET_SCAN = "secret_scan"
    SBOM = "sbom"
    STATIC_SECURITY = "static_security"
    TOUCHED_MUTATION = "touched_mutation"
    PROPERTY_TEST = "property_test"
    DIFFERENTIAL_TEST = "differential_test"
    FLAKY_RERUN = "flaky_rerun"


class VerificationFailureKind(StrEnum):
    INFRASTRUCTURE = "infrastructure"
    TEST = "test"
    PATCH = "patch"
    BUDGET = "budget"
    CANCELLED = "cancelled"
    SECURITY = "security"
    FLAKY = "flaky"


class TestSemantic(StrEnum):
    FAIL_TO_PASS = "fail_to_pass"
    PASS_TO_PASS = "pass_to_pass"
    NEW_BEHAVIOR = "new_behavior"


class VerificationDecision(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    INCONCLUSIVE = "inconclusive"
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


class MemoryVerificationStatus(StrEnum):
    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    REJECTED = "rejected"


class MemoryVerificationMethod(StrEnum):
    DETERMINISTIC_TOOL = "deterministic_tool"
    FAIL_TO_PASS = "fail_to_pass"
    HUMAN_CONFIRMATION = "human_confirmation"
    REPEATED_PROCEDURE = "repeated_procedure"


class MemorySourceKind(StrEnum):
    TOOL_FACT = "tool_fact"
    FAIL_TO_PASS_CASE = "fail_to_pass_case"
    HUMAN_CONFIRMATION = "human_confirmation"
    REPEATED_PROCEDURE = "repeated_procedure"
    MODEL_HYPOTHESIS = "model_hypothesis"
    REJECTED_ISSUE = "rejected_issue"
    RAW_AGENT_LOG = "raw_agent_log"
    RAW_PROMPT = "raw_prompt"


class MemoryLifecycleState(StrEnum):
    CURRENT = "current"
    NEEDS_REVALIDATION = "needs_revalidation"
    STALE = "stale"
    CONFLICTED = "conflicted"


class MemoryChangeKind(StrEnum):
    UNCHANGED = "unchanged"
    COMPATIBLE_CHANGE = "compatible_change"
    DELETED = "deleted"
    CONTRACT_CHANGED = "contract_changed"
    CONTRADICTORY_EVIDENCE = "contradictory_evidence"


class IndexGenerationStatus(StrEnum):
    BUILDING = "building"
    READY = "ready"
    ACTIVE = "active"
    FAILED = "failed"
    RETIRED = "retired"


class CallEdgeResolution(StrEnum):
    PYTHON_AST = "python_ast"
    TREE_SITTER = "tree_sitter"
    LEXICAL = "lexical"
    UNRESOLVED = "unresolved"


class EventType(StrEnum):
    TASK_CREATED_V1 = "codereview.task.created.v1"
    TASK_STARTED_V1 = "codereview.task.started.v1"
    TASK_WAITING_APPROVAL_V1 = "codereview.task.waiting-approval.v1"
    TASK_COMPLETED_V1 = "codereview.task.completed.v1"
    TASK_FAILED_V1 = "codereview.task.failed.v1"
    TASK_CANCELLATION_REQUESTED_V1 = "codereview.task.cancellation-requested.v1"
    TASK_CANCELLED_V1 = "codereview.task.cancelled.v1"
    WORKER_HEARTBEAT_RECORDED_V1 = "codereview.worker.heartbeat-recorded.v1"
    WORKER_STARTED_V1 = "codereview.worker.started.v1"
    WORKER_COMPLETED_V1 = "codereview.worker.completed.v1"
    WORKER_PARTIALLY_COMPLETED_V1 = "codereview.worker.partially-completed.v1"
    WORKER_FAILED_V1 = "codereview.worker.failed.v1"
    WORKER_CANCELLED_V1 = "codereview.worker.cancelled.v1"


class CommandType(StrEnum):
    START_REVIEW = "start_review"
    REQUEST_CANCELLATION = "request_cancellation"
    ANALYZE_CHANGES = "analyze_changes"
    REVIEW_CONTEXT = "review_context"
    JUDGE_ISSUES = "judge_issues"
    SYNTHESIZE_PATCH = "synthesize_patch"
    VERIFY_PATCH = "verify_patch"
    BUILD_REPORT = "build_report"
