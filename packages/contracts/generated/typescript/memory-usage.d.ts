/* Generated from memory-usage.v1.json; do not edit. */

/**
 * This interface was referenced by `MemoryUsage`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `MemoryUsage`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `MemoryUsage`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `MemoryUsage`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * This interface was referenced by `MemoryUsage`'s JSON-Schema
 * via the `definition` "MemoryId".
 */
export type MemoryId = string;
/**
 * Memories actually injected into the task.
 *
 * @maxItems 256
 */
export type MemoryIds = MemoryId[];
/**
 * Owning repository.
 */
export type RepositoryId = string;
/**
 * Task that consumed the memory/index.
 */
export type TaskId = string;
/**
 * Owning tenant.
 */
export type TenantId1 = string;
/**
 * Stable usage identifier.
 */
export type MemoryUsageId = string;
/**
 * UTC usage timestamp.
 */
export type UsedAt = string;
/**
 * This interface was referenced by `MemoryUsage`'s JSON-Schema
 * via the `definition` "MemoryUsageId".
 */
export type MemoryUsageId1 = string;
/**
 * This interface was referenced by `MemoryUsage`'s JSON-Schema
 * via the `definition` "RepositoryId".
 */
export type RepositoryId1 = string;
/**
 * This interface was referenced by `MemoryUsage`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId1 = string;

export interface MemoryUsage {
  index_artifact: ArtifactRef;
  /**
   * Immutable artifact containing the selected memories.
   */
  memory_artifact?: ArtifactRef1 | null;
  memory_ids?: MemoryIds;
  repository_id: RepositoryId;
  task_id: TaskId;
  tenant_id: TenantId1;
  usage_id: MemoryUsageId;
  used_at: UsedAt;
}
/**
 * Immutable active index artifact used by the task.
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
 * This interface was referenced by `MemoryUsage`'s JSON-Schema
 * via the `definition` "ArtifactRef".
 */
export interface ArtifactRef1 {
  artifact_id: ArtifactId;
  content_hash: ContentHash;
  kind: ArtifactKind;
  media_type: MediaType;
  sensitivity: Sensitivity;
  size_bytes: SizeBytes;
  tenant_id: TenantId;
}
