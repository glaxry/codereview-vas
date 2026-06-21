/* Generated from review-task-response.v1.json; do not edit. */

export type BaseSha = string;
export type CompletedAt = string | null;
export type CreatedAt = string;
export type HeadSha = string;
/**
 * This interface was referenced by `ReviewTaskResponse`'s JSON-Schema
 * via the `definition` "RepositoryId".
 */
export type RepositoryId = string;
/**
 * This interface was referenced by `ReviewTaskResponse`'s JSON-Schema
 * via the `definition` "TaskStatus".
 */
export type TaskStatus = "queued" | "running" | "waiting_approval" | "completed" | "failed" | "cancelled";
/**
 * This interface was referenced by `ReviewTaskResponse`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
/**
 * This interface was referenced by `ReviewTaskResponse`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
export type Version = number;

export interface ReviewTaskResponse {
  base_sha: BaseSha;
  completed_at?: CompletedAt;
  created_at: CreatedAt;
  head_sha: HeadSha;
  repository_id: RepositoryId;
  status: TaskStatus;
  task_id: TaskId;
  tenant_id: TenantId;
  version: Version;
}
