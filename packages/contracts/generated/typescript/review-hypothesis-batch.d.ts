/* Generated from review-hypothesis-batch.v1.json; do not edit. */

/**
 * @maxItems 256
 */
export type AffectedSymbols = string[];
/**
 * This interface was referenced by `ReviewHypothesisBatch`'s JSON-Schema
 * via the `definition` "IssueCategory".
 */
export type IssueCategory =
  | "correctness"
  | "security"
  | "performance"
  | "concurrency"
  | "reliability"
  | "maintainability";
export type Claim = string;
export type Confidence = number;
/**
 * @minItems 1
 * @maxItems 32
 */
export type EvidenceClaims = [HypothesisEvidenceClaim, ...HypothesisEvidenceClaim[]];
export type ExpectedBehavior = string;
export type ContentHash = string;
export type EndLine = number;
export type Path = string;
export type StartLine = number;
export type Observation = string;
/**
 * This interface was referenced by `ReviewHypothesisBatch`'s JSON-Schema
 * via the `definition` "HypothesisId".
 */
export type HypothesisId = string;
export type Impact = string;
/**
 * This interface was referenced by `ReviewHypothesisBatch`'s JSON-Schema
 * via the `definition` "ModelInvocationId".
 */
export type ModelInvocationId = string;
export type ModelName = string;
export type ModelProfile = string;
export type PromptId = string;
export type PromptVersion = string;
/**
 * This interface was referenced by `ReviewHypothesisBatch`'s JSON-Schema
 * via the `definition` "Severity".
 */
export type Severity = "critical" | "high" | "medium" | "low" | "info";
/**
 * This interface was referenced by `ReviewHypothesisBatch`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
/**
 * This interface was referenced by `ReviewHypothesisBatch`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
export type Title = string;
/**
 * @maxItems 256
 */
export type Hypotheses = ReviewHypothesis[];

export interface ReviewHypothesisBatch {
  hypotheses?: Hypotheses;
}
/**
 * This interface was referenced by `ReviewHypothesisBatch`'s JSON-Schema
 * via the `definition` "ReviewHypothesis".
 */
export interface ReviewHypothesis {
  affected_symbols?: AffectedSymbols;
  category: IssueCategory;
  claim: Claim;
  confidence: Confidence;
  evidence_claims: EvidenceClaims;
  hypothesis_id: HypothesisId;
  impact: Impact;
  model_invocation: ModelInvocationRef;
  severity: Severity;
  task_id: TaskId;
  tenant_id: TenantId;
  title: Title;
}
/**
 * This interface was referenced by `ReviewHypothesisBatch`'s JSON-Schema
 * via the `definition` "HypothesisEvidenceClaim".
 */
export interface HypothesisEvidenceClaim {
  expected_behavior: ExpectedBehavior;
  location: CodeLocation;
  observation: Observation;
}
/**
 * This interface was referenced by `ReviewHypothesisBatch`'s JSON-Schema
 * via the `definition` "CodeLocation".
 */
export interface CodeLocation {
  content_hash: ContentHash;
  end_line: EndLine;
  path: Path;
  start_line: StartLine;
}
/**
 * This interface was referenced by `ReviewHypothesisBatch`'s JSON-Schema
 * via the `definition` "ModelInvocationRef".
 */
export interface ModelInvocationRef {
  invocation_id: ModelInvocationId;
  model_name: ModelName;
  model_profile: ModelProfile;
  prompt_id: PromptId;
  prompt_version: PromptVersion;
}
