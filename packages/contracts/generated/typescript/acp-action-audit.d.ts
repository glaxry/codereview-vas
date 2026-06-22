/* Generated from acp-action-audit.v1.json; do not edit. */

export type Accepted = boolean;
export type OccurredAt = string;
export type Outcome = string;
/**
 * This interface was referenced by `AcpActionAudit`'s JSON-Schema
 * via the `definition` "AcpActionKind".
 */
export type AcpActionKind = "approve" | "reject";
/**
 * This interface was referenced by `AcpActionAudit`'s JSON-Schema
 * via the `definition` "AcpActionId".
 */
export type AcpActionId = string;
export type Actor = string;
export type IdempotencyKey = string;
export type ProtocolVersion = string;
export type Reason = string;
/**
 * This interface was referenced by `AcpActionAudit`'s JSON-Schema
 * via the `definition` "AcpSessionId".
 */
export type AcpSessionId = string;
export type TargetArtifactHash = string;
/**
 * This interface was referenced by `AcpActionAudit`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
/**
 * This interface was referenced by `AcpActionAudit`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;

export interface AcpActionAudit {
  accepted: Accepted;
  occurred_at: OccurredAt;
  outcome: Outcome;
  request: AcpActionRequest;
}
/**
 * This interface was referenced by `AcpActionAudit`'s JSON-Schema
 * via the `definition` "AcpActionRequest".
 */
export interface AcpActionRequest {
  action: AcpActionKind;
  action_id: AcpActionId;
  actor: Actor;
  idempotency_key: IdempotencyKey;
  protocol_version: ProtocolVersion;
  reason: Reason;
  session_id: AcpSessionId;
  target_artifact_hash: TargetArtifactHash;
  task_id: TaskId;
  tenant_id: TenantId;
}
