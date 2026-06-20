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
export type ResolvedAt = string | null;
/**
 * This interface was referenced by `ConflictSet`'s JSON-Schema
 * via the `definition` "ConflictStatus".
 */
export type ConflictStatus = "open" | "resolved";
export type SubjectFingerprint = string;
/**
 * This interface was referenced by `ConflictSet`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;

export interface ConflictSet {
  conflict_set_id: ConflictSetId;
  memory_ids: MemoryIds;
  repository_id: RepositoryId;
  resolution_memory_id?: MemoryId | null;
  resolved_at?: ResolvedAt;
  status: ConflictStatus;
  subject_fingerprint: SubjectFingerprint;
  tenant_id: TenantId;
}
