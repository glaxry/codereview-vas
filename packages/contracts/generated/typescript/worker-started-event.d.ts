/* Generated from worker-started-event.v1.json; do not edit. */

/**
 * This interface was referenced by `WorkerStartedEvent`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `WorkerStartedEvent`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `WorkerStartedEvent`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `WorkerStartedEvent`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * @maxItems 128
 */
export type ArtifactRefs = ArtifactRef[];
export type CausationId = CommandId | EventId;
/**
 * This interface was referenced by `WorkerStartedEvent`'s JSON-Schema
 * via the `definition` "CommandId".
 */
export type CommandId = string;
/**
 * This interface was referenced by `WorkerStartedEvent`'s JSON-Schema
 * via the `definition` "EventId".
 */
export type EventId = string;
/**
 * This interface was referenced by `WorkerStartedEvent`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
export type Attempt = number;
/**
 * This interface was referenced by `WorkerStartedEvent`'s JSON-Schema
 * via the `definition` "CommandType".
 */
export type CommandType =
  | "start_review"
  | "request_cancellation"
  | "analyze_changes"
  | "review_context"
  | "judge_issues"
  | "synthesize_patch"
  | "verify_patch"
  | "build_report";
export type LeaseExpiresAt = string;
/**
 * This interface was referenced by `WorkerStartedEvent`'s JSON-Schema
 * via the `definition` "WorkerKind".
 */
export type WorkerKind =
  | "change_intelligence"
  | "review"
  | "issue_judge"
  | "patch_synthesis"
  | "verification"
  | "report";
/**
 * This interface was referenced by `WorkerStartedEvent`'s JSON-Schema
 * via the `definition` "WorkerRunId".
 */
export type WorkerRunId = string;
export type Datacontenttype = "application/json";
export type EventType = "codereview.worker.started.v1";
export type OccurredAt = string;
export type InstanceId = string;
export type Name = string;
export type Version = string;
export type SchemaArtifactVersion = string;
export type Sequence = number;
export type Source = string;
export type Specversion = "1.0";
export type Subject = string;
export type Traceparent = string;
export type Tracestate = string | null;
export type WireMajor = 1;

export interface WorkerStartedEvent {
  artifact_refs?: ArtifactRefs;
  causation_id: CausationId;
  correlation_id: TaskId;
  data: WorkerStartedData;
  datacontenttype?: Datacontenttype;
  event_id: EventId;
  event_type?: EventType;
  occurred_at: OccurredAt;
  producer: ProducerMetadata;
  schema_artifact_version: SchemaArtifactVersion;
  sequence: Sequence;
  source: Source;
  specversion?: Specversion;
  subject: Subject;
  task_id: TaskId;
  tenant_id: TenantId;
  trace_context: TraceContext;
  wire_major?: WireMajor;
}
/**
 * This interface was referenced by `WorkerStartedEvent`'s JSON-Schema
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
 * This interface was referenced by `WorkerStartedEvent`'s JSON-Schema
 * via the `definition` "WorkerStartedData".
 */
export interface WorkerStartedData {
  attempt: Attempt;
  command_type: CommandType;
  lease_expires_at: LeaseExpiresAt;
  worker: WorkerKind;
  worker_run_id: WorkerRunId;
}
/**
 * This interface was referenced by `WorkerStartedEvent`'s JSON-Schema
 * via the `definition` "ProducerMetadata".
 */
export interface ProducerMetadata {
  instance_id: InstanceId;
  name: Name;
  version: Version;
}
/**
 * This interface was referenced by `WorkerStartedEvent`'s JSON-Schema
 * via the `definition` "TraceContext".
 */
export interface TraceContext {
  traceparent: Traceparent;
  tracestate?: Tracestate;
}
