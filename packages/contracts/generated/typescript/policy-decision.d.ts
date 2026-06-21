/* Generated from policy-decision.v1.json; do not edit. */

/**
 * This interface was referenced by `PolicyDecision`'s JSON-Schema
 * via the `definition` "CandidateId".
 */
export type CandidateId = string;
export type HardGatePassed = boolean;
export type Rank = number | null;
/**
 * @minItems 1
 * @maxItems 32
 */
export type Reasons = [string, ...string[]];
export type ScoreMicropoints = number | null;
/**
 * @maxItems 64
 */
export type CandidateScores = CandidateScore[];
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
export type Reasons1 = [string, ...string[]];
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
  candidate_scores?: CandidateScores;
  decision: PolicyDecisionKind;
  decision_id: PolicyDecisionId;
  policy_version: PolicyVersion;
  reasons: Reasons1;
  repository_id: RepositoryId;
  selected_candidate_id?: CandidateId | null;
  task_id: TaskId;
  tenant_id: TenantId;
  verification_ids?: VerificationIds;
}
/**
 * This interface was referenced by `PolicyDecision`'s JSON-Schema
 * via the `definition` "CandidateScore".
 */
export interface CandidateScore {
  candidate_id: CandidateId;
  hard_gate_passed: HardGatePassed;
  rank?: Rank;
  reasons: Reasons;
  score_micropoints?: ScoreMicropoints;
}
