/* Generated from conflict-set.v1.json; do not edit. */

/**
 * This interface was referenced by `ConflictSet`'s JSON-Schema
 * via the `definition` "ConflictSetId".
 */
export type ConflictSetId = string;
/**
 * @minItems 2
 * @maxItems 32
 */
export type MemoryIds = [MemoryId, MemoryId, ...MemoryId[]];
/**
 * This interface was referenced by `ConflictSet`'s JSON-Schema
 * via the `definition` "MemoryId".
 */
export type MemoryId = string;
/**
 * This interface was referenced by `ConflictSet`'s JSON-Schema
 * via the `definition` "RepositoryId".
 */
export type RepositoryId = string;
/**
 * Human identity that resolved the conflict.
 */
export type ResolutionActor = string | null;
/**
 * Auditable human resolution rationale.
 */
export type ResolutionReason = string | null;
/**
 * This interface was referenced by `ConflictSet`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `ConflictSet`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `ConflictSet`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `ConflictSet`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
export type ResolvedAt = string | null;
/**
 * This interface was referenced by `ConflictSet`'s JSON-Schema
 * via the `definition` "ConflictStatus".
 */
export type ConflictStatus = "open" | "resolved";
export type SubjectFingerprint = string;

export interface ConflictSet {
  conflict_set_id: ConflictSetId;
  memory_ids: MemoryIds;
  repository_id: RepositoryId;
  resolution_actor?: ResolutionActor;
  resolution_memory_id?: MemoryId | null;
  resolution_reason?: ResolutionReason;
  /**
   * Immutable artifact containing the resolution decision.
   */
  resolution_source_artifact?: ArtifactRef | null;
  resolved_at?: ResolvedAt;
  status: ConflictStatus;
  subject_fingerprint: SubjectFingerprint;
  tenant_id: TenantId;
}
/**
 * This interface was referenced by `ConflictSet`'s JSON-Schema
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
