/* Generated from review-accepted-response.v1.json; do not edit. */

export type IdempotencyKey = string;
/**
 * This interface was referenced by `ReviewAcceptedResponse`'s JSON-Schema
 * via the `definition` "TaskStatus".
 */
export type TaskStatus = "queued" | "running" | "waiting_approval" | "completed" | "failed" | "cancelled";
/**
 * This interface was referenced by `ReviewAcceptedResponse`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;

export interface ReviewAcceptedResponse {
  idempotency_key: IdempotencyKey;
  status: TaskStatus;
  task_id: TaskId;
}
