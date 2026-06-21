/* Generated from create-review-request.v1.json; do not edit. */

export type BaseSha = string;
export type MaxCostMicrousd = number;
export type MaxModelTokens = number;
export type MaxToolCalls = number;
export type TimeoutSeconds = number;
export type HeadSha = string;
export type PolicyVersion = string;
/**
 * This interface was referenced by `CreateReviewRequest`'s JSON-Schema
 * via the `definition` "RepositoryId".
 */
export type RepositoryId = string;
/**
 * @minItems 1
 * @maxItems 16
 */
export type Strategies =
  | [string]
  | [string, string]
  | [string, string, string]
  | [string, string, string, string]
  | [string, string, string, string, string]
  | [string, string, string, string, string, string]
  | [string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string, string, string, string, string, string]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string
    ]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string
    ];
export type WorkflowVersion = string;

export interface CreateReviewRequest {
  base_sha: BaseSha;
  budget: Budget;
  head_sha: HeadSha;
  policy_version: PolicyVersion;
  repository_id: RepositoryId;
  strategies: Strategies;
  workflow_version: WorkflowVersion;
}
/**
 * This interface was referenced by `CreateReviewRequest`'s JSON-Schema
 * via the `definition` "Budget".
 */
export interface Budget {
  max_cost_microusd: MaxCostMicrousd;
  max_model_tokens: MaxModelTokens;
  max_tool_calls: MaxToolCalls;
  timeout_seconds: TimeoutSeconds;
}
