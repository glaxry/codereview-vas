/* Generated from evidence.v1.json; do not edit. */

/**
 * This interface was referenced by `Evidence`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `Evidence`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `Evidence`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `Evidence`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * This interface was referenced by `Evidence`'s JSON-Schema
 * via the `definition` "EvidenceId".
 */
export type EvidenceId = string;
/**
 * This interface was referenced by `Evidence`'s JSON-Schema
 * via the `definition` "EvidenceKind".
 */
export type EvidenceKind =
  | "code"
  | "symbol"
  | "static_analysis"
  | "test_failure"
  | "runtime"
  | "advisory"
  | "human_confirmation";
export type ContentHash1 = string;
export type EndLine = number;
export type Path = string;
export type StartLine = number;
export type Strength = number;
export type Summary = string;
/**
 * This interface was referenced by `Evidence`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;

export interface Evidence {
  artifact: ArtifactRef;
  evidence_id: EvidenceId;
  kind: EvidenceKind;
  location?: CodeLocation | null;
  strength: Strength;
  summary: Summary;
  task_id: TaskId;
  tenant_id: TenantId;
}
/**
 * This interface was referenced by `Evidence`'s JSON-Schema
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
 * This interface was referenced by `Evidence`'s JSON-Schema
 * via the `definition` "CodeLocation".
 */
export interface CodeLocation {
  content_hash: ContentHash1;
  end_line: EndLine;
  path: Path;
  start_line: StartLine;
}
