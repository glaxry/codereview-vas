/* Generated from verification-list-response.v1.json; do not edit. */

export type BaseSha = string;
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "CandidateId".
 */
export type CandidateId = string;
/**
 * @minItems 1
 * @maxItems 256
 */
export type Checks = [CheckResult, ...CheckResult[]];
export type CheckId = string;
export type DurationMs = number;
export type ExitCode = number | null;
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "VerificationFailureKind".
 */
export type VerificationFailureKind =
  | "infrastructure"
  | "test"
  | "patch"
  | "budget"
  | "cancelled"
  | "security"
  | "flaky";
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "CheckKind".
 */
export type CheckKind =
  | "patch_apply"
  | "syntax"
  | "build"
  | "static_analysis"
  | "existing_tests"
  | "regression_tests"
  | "coverage"
  | "diff_coverage"
  | "dependency_scan"
  | "secret_scan"
  | "sbom"
  | "static_security"
  | "touched_mutation"
  | "property_test"
  | "differential_test"
  | "flaky_rerun";
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "CheckStatus".
 */
export type CheckStatus = "passed" | "failed" | "skipped" | "error" | "suspected_flaky";
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "ToolInvocationId".
 */
export type ToolInvocationId = string;
export type ToolName = string;
export type ToolVersion = string;
export type CompletedAt = string;
export type ChangedBranches = number;
export type ChangedLines = number;
export type CoveredChangedBranches = number;
export type CoveredChangedLines = number;
export type DiffBranchCoverage = number;
export type DiffLineCoverage = number;
export type TotalCoverageDelta = number;
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "VerificationDecision".
 */
export type VerificationDecision = "pass" | "fail" | "inconclusive" | "human_review" | "budget_exhausted";
/**
 * @maxItems 256
 */
export type FlakyTests = string[];
export type HardGatePassed = boolean;
export type SandboxImageDigest = string;
export type BaselineFindings = number;
export type CandidateFindings = number;
export type NewFindings = number;
export type ResolvedFindings = number;
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "TestSemantic".
 */
export type TestSemantic = "fail_to_pass" | "pass_to_pass" | "new_behavior";
export type TestId = string;
/**
 * @maxItems 1024
 */
export type TestTransitions = TestTransition[];
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "VerificationId".
 */
export type VerificationId = string;
/**
 * @maxItems 128
 */
export type Results = VerificationResult[];

export interface VerificationListResponse {
  results?: Results;
  task_id: TaskId;
}
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "VerificationResult".
 */
export interface VerificationResult {
  base_sha: BaseSha;
  baseline: ArtifactRef;
  candidate_id: CandidateId;
  checks: Checks;
  completed_at: CompletedAt;
  coverage?: CoverageDelta | null;
  decision: VerificationDecision;
  failure_kind?: VerificationFailureKind | null;
  flaky_tests?: FlakyTests;
  hard_gate_passed: HardGatePassed;
  result: ArtifactRef;
  sandbox_image_digest: SandboxImageDigest;
  static_analysis?: StaticAnalysisDelta | null;
  task_id: TaskId;
  tenant_id: TenantId;
  test_plan: ArtifactRef;
  test_transitions?: TestTransitions;
  verification_id: VerificationId;
}
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "ArtifactRef".
 */
export interface ArtifactRef {
  artifact_id: ArtifactId;
  content_hash: ContentHash;
  kind: ArtifactKind;
  media_type: MediaType;
  sensitivity: Sensitivity;
  size_bytes: SizeBytes;
  tenant_id: TenantId;
}
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "CheckResult".
 */
export interface CheckResult {
  check_id: CheckId;
  duration_ms: DurationMs;
  exit_code?: ExitCode;
  failure_kind?: VerificationFailureKind | null;
  kind: CheckKind;
  output?: ArtifactRef | null;
  status: CheckStatus;
  tool: ToolInvocationRef;
}
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "ToolInvocationRef".
 */
export interface ToolInvocationRef {
  invocation_id: ToolInvocationId;
  tool_name: ToolName;
  tool_version: ToolVersion;
}
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "CoverageDelta".
 */
export interface CoverageDelta {
  changed_branches: ChangedBranches;
  changed_lines: ChangedLines;
  covered_changed_branches: CoveredChangedBranches;
  covered_changed_lines: CoveredChangedLines;
  diff_branch_coverage: DiffBranchCoverage;
  diff_line_coverage: DiffLineCoverage;
  total_coverage_delta: TotalCoverageDelta;
}
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "StaticAnalysisDelta".
 */
export interface StaticAnalysisDelta {
  baseline_findings: BaselineFindings;
  candidate_findings: CandidateFindings;
  new_findings: NewFindings;
  resolved_findings: ResolvedFindings;
}
/**
 * This interface was referenced by `VerificationListResponse`'s JSON-Schema
 * via the `definition` "TestTransition".
 */
export interface TestTransition {
  base_status: CheckStatus;
  candidate_status: CheckStatus;
  semantic: TestSemantic;
  test_id: TestId;
}
