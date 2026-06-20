/* Generated from request-cancellation-command.v1.json; do not edit. */

export type Attempt = number;
export type MaxCostMicrousd = number;
export type MaxModelTokens = number;
export type MaxToolCalls = number;
export type TimeoutSeconds = number;
/**
 * This interface was referenced by `RequestCancellationCommand`'s JSON-Schema
 * via the `definition` "CommandId".
 */
export type CommandId = string;
export type CommandType = "request_cancellation";
export type Reason = string;
export type Deadline = string;
export type IdempotencyKey = string;
export type LeaseSeconds = number;
/**
 * This interface was referenced by `RequestCancellationCommand`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
/**
 * This interface was referenced by `RequestCancellationCommand`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
export type Traceparent = string;
export type Tracestate = string | null;
export type WorkflowVersion = string;

export interface RequestCancellationCommand {
  attempt: Attempt;
  budget: Budget;
  command_id: CommandId;
  data: RequestCancellationData;
  deadline: Deadline;
  idempotency_key: IdempotencyKey;
  lease_seconds: LeaseSeconds;
  task_id: TaskId;
  tenant_id: TenantId;
  trace_context: TraceContext;
  workflow_version: WorkflowVersion;
}
/**
 * This interface was referenced by `RequestCancellationCommand`'s JSON-Schema
 * via the `definition` "Budget".
 */
export interface Budget {
  max_cost_microusd: MaxCostMicrousd;
  max_model_tokens: MaxModelTokens;
  max_tool_calls: MaxToolCalls;
  timeout_seconds: TimeoutSeconds;
}
/**
 * This interface was referenced by `RequestCancellationCommand`'s JSON-Schema
 * via the `definition` "RequestCancellationData".
 */
export interface RequestCancellationData {
  command_type?: CommandType;
  reason: Reason;
}
/**
 * This interface was referenced by `RequestCancellationCommand`'s JSON-Schema
 * via the `definition` "TraceContext".
 */
export interface TraceContext {
  traceparent: Traceparent;
  tracestate?: Tracestate;
}
