/* Generated from webhook-accepted-response.v1.json; do not edit. */

export type DeliveryId = string;
export type Duplicate = boolean;
/**
 * This interface was referenced by `WebhookAcceptedResponse`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;

export interface WebhookAcceptedResponse {
  delivery_id: DeliveryId;
  duplicate: Duplicate;
  task_id: TaskId;
}
