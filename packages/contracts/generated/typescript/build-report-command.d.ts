/* Generated from build-report-command.v1.json; do not edit. */

export type Attempt = number;
export type MaxCostMicrousd = number;
export type MaxModelTokens = number;
export type MaxToolCalls = number;
export type TimeoutSeconds = number;
/**
 * This interface was referenced by `BuildReportCommand`'s JSON-Schema
 * via the `definition` "CommandId".
 */
export type CommandId = string;
export type CommandType = "build_report";
/**
 * This interface was referenced by `BuildReportCommand`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `BuildReportCommand`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `BuildReportCommand`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `BuildReportCommand`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * @maxItems 128
 */
export type InputArtifactRefs = ArtifactRef[];
export type ReportVersion = string;
export type Deadline = string;
export type IdempotencyKey = string;
export type LeaseSeconds = number;
/**
 * This interface was referenced by `BuildReportCommand`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
export type Traceparent = string;
export type Tracestate = string | null;
export type WorkflowVersion = string;

export interface BuildReportCommand {
  attempt: Attempt;
  budget: Budget;
  command_id: CommandId;
  data: BuildReportData;
  deadline: Deadline;
  idempotency_key: IdempotencyKey;
  lease_seconds: LeaseSeconds;
  task_id: TaskId;
  tenant_id: TenantId;
  trace_context: TraceContext;
  workflow_version: WorkflowVersion;
}
/**
 * This interface was referenced by `BuildReportCommand`'s JSON-Schema
 * via the `definition` "Budget".
 */
export interface Budget {
  max_cost_microusd: MaxCostMicrousd;
  max_model_tokens: MaxModelTokens;
  max_tool_calls: MaxToolCalls;
  timeout_seconds: TimeoutSeconds;
}
/**
 * This interface was referenced by `BuildReportCommand`'s JSON-Schema
 * via the `definition` "BuildReportData".
 */
export interface BuildReportData {
  command_type?: CommandType;
  input_artifact_refs?: InputArtifactRefs;
  judgements: ArtifactRef;
  report_version: ReportVersion;
}
/**
 * This interface was referenced by `BuildReportCommand`'s JSON-Schema
 * via the `definition` "ArtifactRef".
 */
export interface ArtifactRef {
  artifact_id: ArtifactId;
  content_hash: ContentHash;
  kind: ArtifactKind;
  media_type: MediaType;
  sensitivity: Sensitivity;
  size_bytes: SizeBytes;
  tenant_id: TenantId;
}
/**
 * This interface was referenced by `BuildReportCommand`'s JSON-Schema
 * via the `definition` "TraceContext".
 */
export interface TraceContext {
  traceparent: Traceparent;
  tracestate?: Tracestate;
}
