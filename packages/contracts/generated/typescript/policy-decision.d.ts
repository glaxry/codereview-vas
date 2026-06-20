/* Generated from policy-decision.v1.json; do not edit. */

/**
 * This interface was referenced by `PolicyDecision`'s JSON-Schema
 * via the `definition` "PolicyDecisionKind".
 */
export type PolicyDecisionKind = "allow" | "deny" | "require_approval";
/**
 * This interface was referenced by `PolicyDecision`'s JSON-Schema
 * via the `definition` "PolicyDecisionId".
 */
export type PolicyDecisionId = string;
export type PolicyVersion = string;
/**
 * @minItems 1
 * @maxItems 64
 */
export type Reasons = [string, ...string[]];
/**
 * This interface was referenced by `PolicyDecision`'s JSON-Schema
 * via the `definition` "RepositoryId".
 */
export type RepositoryId = string;
/**
 * This interface was referenced by `PolicyDecision`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
/**
 * This interface was referenced by `PolicyDecision`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * This interface was referenced by `PolicyDecision`'s JSON-Schema
 * via the `definition` "VerificationId".
 */
export type VerificationId = string;
/**
 * @maxItems 64
 */
export type VerificationIds = VerificationId[];

export interface PolicyDecision {
  decision: PolicyDecisionKind;
  decision_id: PolicyDecisionId;
  policy_version: PolicyVersion;
  reasons: Reasons;
  repository_id: RepositoryId;
  task_id: TaskId;
  tenant_id: TenantId;
  verification_ids?: VerificationIds;
}
