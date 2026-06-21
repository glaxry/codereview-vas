/* Generated from issue-judgement-batch.v1.json; do not edit. */

/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "JudgementDecision".
 */
export type JudgementDecision = "accepted" | "rejected" | "inconclusive";
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "EvidenceId".
 */
export type EvidenceId = string;
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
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
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
/**
 * @maxItems 128
 */
export type Evidence = Evidence1[];
export type Grounded = boolean;
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "HypothesisId".
 */
export type HypothesisId = string;
/**
 * @maxItems 256
 */
export type AffectedSymbols = string[];
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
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
 * @maxItems 128
 */
export type CounterEvidence = Evidence1[];
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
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
export type Evidence2 = [Evidence1, ...Evidence1[]];
export type Fingerprint = string;
export type Impact = string;
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "IssueId".
 */
export type IssueId = string;
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "Novelty".
 */
export type Novelty = "introduced" | "pre_existing" | "unknown";
export type ProposedFixIntent = string | null;
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "Severity".
 */
export type Severity = "critical" | "high" | "medium" | "low" | "info";
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "IssueStatus".
 */
export type IssueStatus = "hypothesis" | "grounded" | "accepted" | "rejected" | "fixed" | "human_review";
export type Title = string;
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "JudgementId".
 */
export type JudgementId = string;
/**
 * @minItems 1
 * @maxItems 32
 */
export type Reasons = [string, ...string[]];
/**
 * @maxItems 256
 */
export type Judgements = IssueJudgement[];

export interface IssueJudgementBatch {
  judgements?: Judgements;
}
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "IssueJudgement".
 */
export interface IssueJudgement {
  decision: JudgementDecision;
  evidence?: Evidence;
  grounded: Grounded;
  hypothesis_id: HypothesisId;
  issue?: ReviewIssue | null;
  judgement_id: JudgementId;
  reasons: Reasons;
  task_id: TaskId;
  tenant_id: TenantId;
}
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "Evidence".
 */
export interface Evidence1 {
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
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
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
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "CodeLocation".
 */
export interface CodeLocation {
  content_hash: ContentHash1;
  end_line: EndLine;
  path: Path;
  start_line: StartLine;
}
/**
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "ReviewIssue".
 */
export interface ReviewIssue {
  affected_symbols?: AffectedSymbols;
  category: IssueCategory;
  claim: Claim;
  confidence: Confidence;
  counter_evidence?: CounterEvidence;
  detector_versions?: DetectorVersions;
  evidence: Evidence2;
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
 * This interface was referenced by `IssueJudgementBatch`'s JSON-Schema
 * via the `definition` "ToolInvocationRef".
 */
export interface ToolInvocationRef {
  invocation_id: ToolInvocationId;
  tool_name: ToolName;
  tool_version: ToolVersion;
}
