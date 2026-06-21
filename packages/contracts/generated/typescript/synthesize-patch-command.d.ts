/* Generated from synthesize-patch-command.v1.json; do not edit. */

export type Attempt = number;
export type MaxCostMicrousd = number;
export type MaxModelTokens = number;
export type MaxToolCalls = number;
export type TimeoutSeconds = number;
/**
 * This interface was referenced by `SynthesizePatchCommand`'s JSON-Schema
 * via the `definition` "CommandId".
 */
export type CommandId = string;
/**
 * This interface was referenced by `SynthesizePatchCommand`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `SynthesizePatchCommand`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `SynthesizePatchCommand`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `SynthesizePatchCommand`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
export type AllowTestChanges = boolean;
export type BaseSha = string;
export type CandidateCount = number;
export type CommandType = "synthesize_patch";
export type GeneratorVersion = string;
/**
 * @maxItems 128
 */
export type InputArtifactRefs = ArtifactRef[];
export type MaxChangedFiles = number;
export type MaxChangedLines = number;
export type Deadline = string;
export type IdempotencyKey = string;
export type LeaseSeconds = number;
/**
 * This interface was referenced by `SynthesizePatchCommand`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
export type Traceparent = string;
export type Tracestate = string | null;
export type WorkflowVersion = string;

export interface SynthesizePatchCommand {
  attempt: Attempt;
  budget: Budget;
  command_id: CommandId;
  data: SynthesizePatchData;
  deadline: Deadline;
  idempotency_key: IdempotencyKey;
  lease_seconds: LeaseSeconds;
  task_id: TaskId;
  tenant_id: TenantId;
  trace_context: TraceContext;
  workflow_version: WorkflowVersion;
}
/**
 * This interface was referenced by `SynthesizePatchCommand`'s JSON-Schema
 * via the `definition` "Budget".
 */
export interface Budget {
  max_cost_microusd: MaxCostMicrousd;
  max_model_tokens: MaxModelTokens;
  max_tool_calls: MaxToolCalls;
  timeout_seconds: TimeoutSeconds;
}
/**
 * This interface was referenced by `SynthesizePatchCommand`'s JSON-Schema
 * via the `definition` "SynthesizePatchData".
 */
export interface SynthesizePatchData {
  accepted_issue: ArtifactRef;
  allow_test_changes?: AllowTestChanges;
  base_sha: BaseSha;
  candidate_count: CandidateCount;
  command_type?: CommandType;
  context_pack: ArtifactRef;
  generator_version: GeneratorVersion;
  input_artifact_refs?: InputArtifactRefs;
  max_changed_files: MaxChangedFiles;
  max_changed_lines: MaxChangedLines;
}
/**
 * This interface was referenced by `SynthesizePatchCommand`'s JSON-Schema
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
 * This interface was referenced by `SynthesizePatchCommand`'s JSON-Schema
 * via the `definition` "TraceContext".
 */
export interface TraceContext {
  traceparent: Traceparent;
  tracestate?: Tracestate;
}
