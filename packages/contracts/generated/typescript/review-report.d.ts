/* Generated from review-report.v1.json; do not edit. */

export type BaseSha = string;
export type GeneratedAt = string;
export type HeadSha = string;
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * @maxItems 256
 */
export type AffectedSymbols = string[];
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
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
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "EvidenceId".
 */
export type EvidenceId = string;
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "EvidenceKind".
 */
export type EvidenceKind =
  | "code"
  | "symbol"
  | "static_analysis"
  | "test_failure"
  | "runtime"
  | "advisory"
  | "human_confirmation";
export type ContentHash1 = string;
export type EndLine = number;
export type Path = string;
export type StartLine = number;
export type Strength = number;
export type Summary = string;
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
/**
 * @maxItems 128
 */
export type CounterEvidence = Evidence[];
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "ToolInvocationId".
 */
export type ToolInvocationId = string;
export type ToolName = string;
export type ToolVersion = string;
/**
 * @maxItems 64
 */
export type DetectorVersions = ToolInvocationRef[];
/**
 * @minItems 1
 * @maxItems 128
 */
export type Evidence1 = [Evidence, ...Evidence[]];
export type Fingerprint = string;
export type Impact = string;
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "IssueId".
 */
export type IssueId = string;
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "Novelty".
 */
export type Novelty = "introduced" | "pre_existing" | "unknown";
export type ProposedFixIntent = string | null;
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "Severity".
 */
export type Severity = "critical" | "high" | "medium" | "low" | "info";
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "IssueStatus".
 */
export type IssueStatus = "hypothesis" | "grounded" | "accepted" | "rejected" | "fixed" | "human_review";
export type Title = string;
/**
 * @maxItems 2048
 */
export type Issues = ReviewIssue[];
export type CommitSha = string;
export type ModelName = string;
export type ModelProfile = string;
export type PolicyVersion = string;
export type PromptId = string;
export type PromptVersion = string;
/**
 * @minItems 1
 * @maxItems 64
 */
export type ToolVersions = [ToolInvocationRef, ...ToolInvocationRef[]];
export type WorkflowVersion = string;
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "ReportId".
 */
export type ReportId = string;
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "RepositoryId".
 */
export type RepositoryId = string;

export interface ReviewReport {
  base_sha: BaseSha;
  generated_at: GeneratedAt;
  head_sha: HeadSha;
  invocation_metadata_artifact?: ArtifactRef | null;
  issues?: Issues;
  json_artifact?: ArtifactRef | null;
  markdown_artifact?: ArtifactRef | null;
  provenance: ReviewProvenance;
  report_id: ReportId;
  repository_id: RepositoryId;
  task_id: TaskId;
  tenant_id: TenantId;
}
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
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
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "ReviewIssue".
 */
export interface ReviewIssue {
  affected_symbols?: AffectedSymbols;
  category: IssueCategory;
  claim: Claim;
  confidence: Confidence;
  counter_evidence?: CounterEvidence;
  detector_versions?: DetectorVersions;
  evidence: Evidence1;
  fingerprint: Fingerprint;
  impact: Impact;
  issue_id: IssueId;
  location: CodeLocation;
  novelty: Novelty;
  proposed_fix_intent?: ProposedFixIntent;
  severity: Severity;
  status: IssueStatus;
  task_id: TaskId;
  tenant_id: TenantId;
  title: Title;
}
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "Evidence".
 */
export interface Evidence {
  artifact: ArtifactRef;
  evidence_id: EvidenceId;
  kind: EvidenceKind;
  location?: CodeLocation | null;
  strength: Strength;
  summary: Summary;
  task_id: TaskId;
  tenant_id: TenantId;
}
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "CodeLocation".
 */
export interface CodeLocation {
  content_hash: ContentHash1;
  end_line: EndLine;
  path: Path;
  start_line: StartLine;
}
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "ToolInvocationRef".
 */
export interface ToolInvocationRef {
  invocation_id: ToolInvocationId;
  tool_name: ToolName;
  tool_version: ToolVersion;
}
/**
 * This interface was referenced by `ReviewReport`'s JSON-Schema
 * via the `definition` "ReviewProvenance".
 */
export interface ReviewProvenance {
  commit_sha: CommitSha;
  model_name: ModelName;
  model_profile: ModelProfile;
  policy_version: PolicyVersion;
  prompt_id: PromptId;
  prompt_version: PromptVersion;
  tool_versions: ToolVersions;
  workflow_version: WorkflowVersion;
}
