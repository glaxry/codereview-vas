/* Generated from patch-candidate-batch.v1.json; do not edit. */

/**
 * @minItems 2
 * @maxItems 3
 */
export type Candidates = [PatchCandidate, PatchCandidate] | [PatchCandidate, PatchCandidate, PatchCandidate];
/**
 * @maxItems 32
 */
export type Assumptions = string[];
export type BaseSha = string;
/**
 * This interface was referenced by `PatchCandidateBatch`'s JSON-Schema
 * via the `definition` "CandidateId".
 */
export type CandidateId = string;
/**
 * @minItems 1
 * @maxItems 3
 */
export type ChangedFiles = [string] | [string, string] | [string, string, string];
export type ChangedLines = number;
/**
 * This interface was referenced by `PatchCandidateBatch`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `PatchCandidateBatch`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `PatchCandidateBatch`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `PatchCandidateBatch`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * This interface was referenced by `PatchCandidateBatch`'s JSON-Schema
 * via the `definition` "ModelInvocationId".
 */
export type ModelInvocationId = string;
export type ModelName = string;
export type ModelProfile = string;
export type PromptId = string;
export type PromptVersion = string;
export type GeneratorVersion = string;
export type Hypothesis = string;
export type Intent = string;
/**
 * This interface was referenced by `PatchCandidateBatch`'s JSON-Schema
 * via the `definition` "IssueId".
 */
export type IssueId = string;
/**
 * @maxItems 32
 */
export type RiskFlags = string[];
export type PatchCandidateStatus = "proposed" | "verification_pending" | "verified" | "rejected" | "superseded";
/**
 * @minItems 1
 * @maxItems 3
 */
export type TargetBlobs = [TargetBlob] | [TargetBlob, TargetBlob] | [TargetBlob, TargetBlob, TargetBlob];
export type BlobSha = string;
export type Path = string;
/**
 * This interface was referenced by `PatchCandidateBatch`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
/**
 * This interface was referenced by `PatchCandidateBatch`'s JSON-Schema
 * via the `definition` "PatchCandidateStatus".
 */
export type PatchCandidateStatus1 = "proposed" | "verification_pending" | "verified" | "rejected" | "superseded";

export interface PatchCandidateBatch {
  candidates: Candidates;
}
/**
 * This interface was referenced by `PatchCandidateBatch`'s JSON-Schema
 * via the `definition` "PatchCandidate".
 */
export interface PatchCandidate {
  assumptions?: Assumptions;
  base_sha: BaseSha;
  candidate_id: CandidateId;
  changed_files: ChangedFiles;
  changed_lines: ChangedLines;
  diff: ArtifactRef;
  generator: ModelInvocationRef;
  generator_version: GeneratorVersion;
  hypothesis: Hypothesis;
  intent: Intent;
  issue_id: IssueId;
  risk_flags?: RiskFlags;
  status?: PatchCandidateStatus;
  target_blobs: TargetBlobs;
  task_id: TaskId;
  tenant_id: TenantId;
}
/**
 * This interface was referenced by `PatchCandidateBatch`'s JSON-Schema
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
 * This interface was referenced by `PatchCandidateBatch`'s JSON-Schema
 * via the `definition` "ModelInvocationRef".
 */
export interface ModelInvocationRef {
  invocation_id: ModelInvocationId;
  model_name: ModelName;
  model_profile: ModelProfile;
  prompt_id: PromptId;
  prompt_version: PromptVersion;
}
/**
 * This interface was referenced by `PatchCandidateBatch`'s JSON-Schema
 * via the `definition` "TargetBlob".
 */
export interface TargetBlob {
  blob_sha: BlobSha;
  path: Path;
}
