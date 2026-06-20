/* Generated from start-review-command.v1.json; do not edit. */

export type Attempt = number;
export type MaxCostMicrousd = number;
export type MaxModelTokens = number;
export type MaxToolCalls = number;
export type TimeoutSeconds = number;
/**
 * This interface was referenced by `StartReviewCommand`'s JSON-Schema
 * via the `definition` "CommandId".
 */
export type CommandId = string;
export type BaseSha = string;
export type CommandType = "start_review";
export type HeadSha = string;
export type Deadline = string;
export type IdempotencyKey = string;
export type LeaseSeconds = number;
/**
 * This interface was referenced by `StartReviewCommand`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
/**
 * This interface was referenced by `StartReviewCommand`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
export type Traceparent = string;
export type Tracestate = string | null;
export type WorkflowVersion = string;

export interface StartReviewCommand {
  attempt: Attempt;
  budget: Budget;
  command_id: CommandId;
  data: StartReviewData;
  deadline: Deadline;
  idempotency_key: IdempotencyKey;
  lease_seconds: LeaseSeconds;
  task_id: TaskId;
  tenant_id: TenantId;
  trace_context: TraceContext;
  workflow_version: WorkflowVersion;
}
/**
 * This interface was referenced by `StartReviewCommand`'s JSON-Schema
 * via the `definition` "Budget".
 */
export interface Budget {
  max_cost_microusd: MaxCostMicrousd;
  max_model_tokens: MaxModelTokens;
  max_tool_calls: MaxToolCalls;
  timeout_seconds: TimeoutSeconds;
}
/**
 * This interface was referenced by `StartReviewCommand`'s JSON-Schema
 * via the `definition` "StartReviewData".
 */
export interface StartReviewData {
  base_sha: BaseSha;
  command_type?: CommandType;
  head_sha: HeadSha;
}
/**
 * This interface was referenced by `StartReviewCommand`'s JSON-Schema
 * via the `definition` "TraceContext".
 */
export interface TraceContext {
  traceparent: Traceparent;
  tracestate?: Tracestate;
}
