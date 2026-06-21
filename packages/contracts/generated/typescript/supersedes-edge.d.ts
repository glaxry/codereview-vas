/* Generated from supersedes-edge.v1.json; do not edit. */

/**
 * Human actor that approved supersession.
 */
export type ActorIdentity = string;
/**
 * UTC edge creation timestamp.
 */
export type CreatedAt = string;
/**
 * Stable edge identifier.
 */
export type SupersedesEdgeId = string;
/**
 * Auditable reason for supersession.
 */
export type Reason = string;
/**
 * Owning repository.
 */
export type RepositoryId = string;
/**
 * This interface was referenced by `SupersedesEdge`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `SupersedesEdge`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `SupersedesEdge`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `SupersedesEdge`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * Older memory being superseded.
 */
export type MemoryId = string;
/**
 * New memory that supersedes the old one.
 */
export type MemoryId1 = string;
/**
 * Owning tenant.
 */
export type TenantId1 = string;
/**
 * This interface was referenced by `SupersedesEdge`'s JSON-Schema
 * via the `definition` "MemoryId".
 */
export type MemoryId2 = string;
/**
 * This interface was referenced by `SupersedesEdge`'s JSON-Schema
 * via the `definition` "RepositoryId".
 */
export type RepositoryId1 = string;
/**
 * This interface was referenced by `SupersedesEdge`'s JSON-Schema
 * via the `definition` "SupersedesEdgeId".
 */
export type SupersedesEdgeId1 = string;

export interface SupersedesEdge {
  actor_identity: ActorIdentity;
  created_at: CreatedAt;
  edge_id: SupersedesEdgeId;
  reason: Reason;
  repository_id: RepositoryId;
  source_artifact: ArtifactRef;
  superseded_memory_id: MemoryId;
  superseding_memory_id: MemoryId1;
  tenant_id: TenantId1;
}
/**
 * Immutable human-decision artifact.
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
 * This interface was referenced by `SupersedesEdge`'s JSON-Schema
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
