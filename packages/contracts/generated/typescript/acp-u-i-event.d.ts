/* Generated from acp-u-i-event.v1.json; do not edit. */

/**
 * This interface was referenced by `AcpUIEvent`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `AcpUIEvent`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `AcpUIEvent`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `AcpUIEvent`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * This interface was referenced by `AcpUIEvent`'s JSON-Schema
 * via the `definition` "CandidateId".
 */
export type CandidateId = string;
export type Decision = string | null;
/**
 * This interface was referenced by `AcpUIEvent`'s JSON-Schema
 * via the `definition` "EventId".
 */
export type EventId = string;
/**
 * This interface was referenced by `AcpUIEvent`'s JSON-Schema
 * via the `definition` "IssueId".
 */
export type IssueId = string;
/**
 * This interface was referenced by `AcpUIEvent`'s JSON-Schema
 * via the `definition` "AcpUIEventKind".
 */
export type AcpUIEventKind =
  | "review_started"
  | "issue_accepted"
  | "patch_candidate_completed"
  | "verification_progressed"
  | "policy_decision_completed"
  | "review_cancelled";
export type ContentHash1 = string;
export type EndLine = number;
export type Path = string;
export type StartLine = number;
export type OccurredAt = string;
export type ProgressPercent = number | null;
export type ProtocolVersion = string;
export type Sequence = number;
/**
 * This interface was referenced by `AcpUIEvent`'s JSON-Schema
 * via the `definition` "AcpSessionId".
 */
export type AcpSessionId = string;
/**
 * This interface was referenced by `AcpUIEvent`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
/**
 * This interface was referenced by `AcpUIEvent`'s JSON-Schema
 * via the `definition` "VerificationId".
 */
export type VerificationId = string;

export interface AcpUIEvent {
  artifact?: ArtifactRef | null;
  candidate_id?: CandidateId | null;
  decision?: Decision;
  event_id: EventId;
  issue_id?: IssueId | null;
  kind: AcpUIEventKind;
  location?: CodeLocation | null;
  occurred_at: OccurredAt;
  progress_percent?: ProgressPercent;
  protocol_version: ProtocolVersion;
  sequence: Sequence;
  session_id: AcpSessionId;
  task_id: TaskId;
  tenant_id: TenantId;
  verification_id?: VerificationId | null;
}
/**
 * This interface was referenced by `AcpUIEvent`'s JSON-Schema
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
 * This interface was referenced by `AcpUIEvent`'s JSON-Schema
 * via the `definition` "CodeLocation".
 */
export interface CodeLocation {
  content_hash: ContentHash1;
  end_line: EndLine;
  path: Path;
  start_line: StartLine;
}
