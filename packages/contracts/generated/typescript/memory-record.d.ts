/* Generated from memory-record.v1.json; do not edit. */

export type Confidence = number;
export type CreatedAt = string;
/**
 * This interface was referenced by `MemoryRecord`'s JSON-Schema
 * via the `definition` "MemoryFreshness".
 */
export type MemoryFreshness = "current" | "stale" | "invalidated" | "conflicted";
export type InvalidatedAt = string | null;
/**
 * This interface was referenced by `MemoryRecord`'s JSON-Schema
 * via the `definition` "MemoryId".
 */
export type MemoryId = string;
/**
 * This interface was referenced by `MemoryRecord`'s JSON-Schema
 * via the `definition` "MemoryType".
 */
export type MemoryType = "semantic_fact" | "repository_convention" | "failure_pattern" | "verified_decision";
/**
 * This interface was referenced by `MemoryRecord`'s JSON-Schema
 * via the `definition` "RepositoryId".
 */
export type RepositoryId = string;
/**
 * @minItems 1
 * @maxItems 128
 */
export type SourceArtifacts = [ArtifactRef, ...ArtifactRef[]];
/**
 * This interface was referenced by `MemoryRecord`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `MemoryRecord`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `MemoryRecord`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `MemoryRecord`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
export type Statement = string;
/**
 * @minItems 1
 * @maxItems 128
 */
export type SubjectFingerprints = [string, ...string[]];
export type ValidFromSha = string;
export type ValidToSha = string | null;

export interface MemoryRecord {
  confidence: Confidence;
  created_at: CreatedAt;
  freshness: MemoryFreshness;
  invalidated_at?: InvalidatedAt;
  memory_id: MemoryId;
  memory_type: MemoryType;
  repository_id: RepositoryId;
  source_artifacts: SourceArtifacts;
  statement: Statement;
  subject_fingerprints: SubjectFingerprints;
  tenant_id: TenantId;
  valid_from_sha: ValidFromSha;
  valid_to_sha?: ValidToSha;
}
/**
 * This interface was referenced by `MemoryRecord`'s JSON-Schema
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
