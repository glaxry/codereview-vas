/* Generated from check-result.v1.json; do not edit. */

export type CheckId = string;
export type DurationMs = number;
export type ErrorCode = string | null;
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
export type CheckStatus = "passed" | "failed" | "skipped" | "error";

export interface CheckResult {
  check_id: CheckId;
  duration_ms: DurationMs;
  error_code?: ErrorCode;
  output?: ArtifactRef | null;
  status: CheckStatus;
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
