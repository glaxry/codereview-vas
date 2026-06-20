/* Generated from review-task-projection.v1.json; do not edit. */

/**
 * This interface was referenced by `ReviewTaskProjection`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `ReviewTaskProjection`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `ReviewTaskProjection`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `ReviewTaskProjection`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * @maxItems 1024
 */
export type ArtifactRefs = ArtifactRef[];
/**
 * This interface was referenced by `ReviewTaskProjection`'s JSON-Schema
 * via the `definition` "CandidateId".
 */
export type CandidateId = string;
/**
 * This interface was referenced by `ReviewTaskProjection`'s JSON-Schema
 * via the `definition` "PolicyDecisionKind".
 */
export type PolicyDecisionKind = "allow" | "deny" | "require_approval";
export type Critical = number;
export type High = number;
export type Info = number;
export type Low = number;
export type Medium = number;
/**
 * This interface was referenced by `ReviewTaskProjection`'s JSON-Schema
 * via the `definition` "EventId".
 */
export type EventId = string;
/**
 * This interface was referenced by `ReviewTaskProjection`'s JSON-Schema
 * via the `definition` "TaskStatus".
 */
export type TaskStatus = "queued" | "running" | "waiting_approval" | "completed" | "failed" | "cancelled";
/**
 * This interface was referenced by `ReviewTaskProjection`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
export type Version = number;

export interface ReviewTaskProjection {
  artifact_refs?: ArtifactRefs;
  best_candidate_id?: CandidateId | null;
  final_decision?: PolicyDecisionKind | null;
  issue_counts?: IssueCounts;
  last_event_id: EventId;
  status: TaskStatus;
  task_id: TaskId;
  tenant_id: TenantId;
  version: Version;
}
/**
 * This interface was referenced by `ReviewTaskProjection`'s JSON-Schema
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
export interface IssueCounts {
  critical?: Critical;
  high?: High;
  info?: Info;
  low?: Low;
  medium?: Medium;
}
/**
 * This interface was referenced by `ReviewTaskProjection`'s JSON-Schema
 * via the `definition` "IssueCounts".
 */
export interface IssueCounts1 {
  critical?: Critical;
  high?: High;
  info?: Info;
  low?: Low;
  medium?: Medium;
}
