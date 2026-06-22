/* Generated from acp-workspace-ref.v1.json; do not edit. */

export type BaseSha = string;
export type Dirty = boolean;
export type HeadSha = string | null;
/**
 * This interface was referenced by `AcpWorkspaceRef`'s JSON-Schema
 * via the `definition` "AcpWorkspaceKind".
 */
export type AcpWorkspaceKind = "remote_commit" | "local_snapshot";
/**
 * This interface was referenced by `AcpWorkspaceRef`'s JSON-Schema
 * via the `definition` "RepositoryId".
 */
export type RepositoryId = string;
export type SnapshotHash = string | null;

export interface AcpWorkspaceRef {
  base_sha: BaseSha;
  dirty: Dirty;
  head_sha?: HeadSha;
  kind: AcpWorkspaceKind;
  repository_id: RepositoryId;
  snapshot_hash?: SnapshotHash;
}
