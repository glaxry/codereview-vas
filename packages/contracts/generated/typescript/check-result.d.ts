/* Generated from check-result.v1.json; do not edit. */

export type CheckId = string;
export type DurationMs = number;
export type ExitCode = number | null;
/**
 * This interface was referenced by `CheckResult`'s JSON-Schema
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
 * This interface was referenced by `CheckResult`'s JSON-Schema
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
 * This interface was referenced by `CheckResult`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `CheckResult`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `CheckResult`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `CheckResult`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * This interface was referenced by `CheckResult`'s JSON-Schema
 * via the `definition` "CheckStatus".
 */
export type CheckStatus = "passed" | "failed" | "skipped" | "error" | "suspected_flaky";
/**
 * This interface was referenced by `CheckResult`'s JSON-Schema
 * via the `definition` "ToolInvocationId".
 */
export type ToolInvocationId = string;
export type ToolName = string;
export type ToolVersion = string;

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
 * This interface was referenced by `CheckResult`'s JSON-Schema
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
 * This interface was referenced by `CheckResult`'s JSON-Schema
 * via the `definition` "ToolInvocationRef".
 */
export interface ToolInvocationRef {
  invocation_id: ToolInvocationId;
  tool_name: ToolName;
  tool_version: ToolVersion;
}
