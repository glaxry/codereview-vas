/* Generated from procedural-policy.v1.json; do not edit. */

/**
 * Human actor that approved the procedure.
 */
export type ApprovedBy = string;
/**
 * Calibrated confidence.
 */
export type Confidence = number;
/**
 * UTC creation timestamp.
 */
export type CreatedAt = string;
/**
 * Curator implementation or human actor.
 */
export type CreatedBy = string;
/**
 * Commit-aware lifecycle state.
 */
export type MemoryLifecycleState = "current" | "needs_revalidation" | "stale" | "conflicted";
/**
 * Stable memory identifier.
 */
export type MemoryId = string;
/**
 * Stable repository policy key.
 */
export type PolicyKey = string;
/**
 * Version of the verified procedure.
 */
export type PolicyVersion = string;
/**
 * Owning repository.
 */
export type RepositoryId = string;
/**
 * Memory object schema version.
 */
export type SchemaVersion = 1;
/**
 * Immutable provenance artifacts.
 *
 * @minItems 1
 * @maxItems 128
 */
export type SourceArtifacts = [ArtifactRef, ...ArtifactRef[]];
/**
 * This interface was referenced by `ProceduralPolicy`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `ProceduralPolicy`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `ProceduralPolicy`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `ProceduralPolicy`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * Verified statement; never raw Agent output.
 */
export type Statement = string;
/**
 * Symbols, paths, contracts or policies affected by this memory.
 *
 * @minItems 1
 * @maxItems 128
 */
export type SubjectFingerprints = [string, ...string[]];
/**
 * Owning tenant.
 */
export type TenantId1 = string;
/**
 * Repository branch or branch pattern scope.
 */
export type BranchScope = string;
/**
 * First commit at which the fact is valid.
 */
export type ValidFromCommit = string;
/**
 * Last valid commit when the range has been closed.
 */
export type ValidToCommit = string | null;
/**
 * Immutable artifacts that support the verification decision.
 *
 * @minItems 1
 * @maxItems 32
 */
export type EvidenceArtifacts = [ArtifactRef, ...ArtifactRef[]];
/**
 * Evidence method used for verification.
 */
export type MemoryVerificationMethod =
  | "deterministic_tool"
  | "fail_to_pass"
  | "human_confirmation"
  | "repeated_procedure";
/**
 * Origin category used by the write gate.
 */
export type MemorySourceKind =
  | "tool_fact"
  | "fail_to_pass_case"
  | "human_confirmation"
  | "repeated_procedure"
  | "model_hypothesis"
  | "rejected_issue"
  | "raw_agent_log"
  | "raw_prompt";
/**
 * Explicit verification state.
 */
export type MemoryVerificationStatus = "unverified" | "verified" | "rejected";
/**
 * UTC verification timestamp.
 */
export type VerifiedAt = string;
/**
 * Tool identity or human actor that verified the fact.
 */
export type VerifierIdentity = string;
/**
 * This interface was referenced by `ProceduralPolicy`'s JSON-Schema
 * via the `definition` "MemoryId".
 */
export type MemoryId1 = string;
/**
 * This interface was referenced by `ProceduralPolicy`'s JSON-Schema
 * via the `definition` "MemoryLifecycleState".
 */
export type MemoryLifecycleState1 = "current" | "needs_revalidation" | "stale" | "conflicted";
/**
 * This interface was referenced by `ProceduralPolicy`'s JSON-Schema
 * via the `definition` "MemorySourceKind".
 */
export type MemorySourceKind1 =
  | "tool_fact"
  | "fail_to_pass_case"
  | "human_confirmation"
  | "repeated_procedure"
  | "model_hypothesis"
  | "rejected_issue"
  | "raw_agent_log"
  | "raw_prompt";
/**
 * This interface was referenced by `ProceduralPolicy`'s JSON-Schema
 * via the `definition` "MemoryVerificationMethod".
 */
export type MemoryVerificationMethod1 =
  | "deterministic_tool"
  | "fail_to_pass"
  | "human_confirmation"
  | "repeated_procedure";
/**
 * This interface was referenced by `ProceduralPolicy`'s JSON-Schema
 * via the `definition` "MemoryVerificationStatus".
 */
export type MemoryVerificationStatus1 = "unverified" | "verified" | "rejected";
/**
 * This interface was referenced by `ProceduralPolicy`'s JSON-Schema
 * via the `definition` "RepositoryId".
 */
export type RepositoryId1 = string;

export interface ProceduralPolicy {
  approved_by: ApprovedBy;
  confidence: Confidence;
  created_at: CreatedAt;
  created_by: CreatedBy;
  freshness: MemoryLifecycleState;
  memory_id: MemoryId;
  policy_key: PolicyKey;
  policy_version: PolicyVersion;
  repository_id: RepositoryId;
  schema_version?: SchemaVersion;
  source_artifacts: SourceArtifacts;
  statement: Statement;
  subject_fingerprints: SubjectFingerprints;
  tenant_id: TenantId1;
  validity: ValidityRange;
  verification: MemoryVerification;
}
/**
 * This interface was referenced by `ProceduralPolicy`'s JSON-Schema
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
 * Commit-aware validity range.
 */
export interface ValidityRange {
  branch_scope: BranchScope;
  valid_from_commit: ValidFromCommit;
  valid_to_commit?: ValidToCommit;
}
/**
 * Verified-only write-gate evidence.
 */
export interface MemoryVerification {
  evidence_artifacts: EvidenceArtifacts;
  method: MemoryVerificationMethod;
  source_kind: MemorySourceKind;
  status: MemoryVerificationStatus;
  verified_at: VerifiedAt;
  verifier_identity: VerifierIdentity;
}
/**
 * This interface was referenced by `ProceduralPolicy`'s JSON-Schema
 * via the `definition` "MemoryVerification".
 */
export interface MemoryVerification1 {
  evidence_artifacts: EvidenceArtifacts;
  method: MemoryVerificationMethod;
  source_kind: MemorySourceKind;
  status: MemoryVerificationStatus;
  verified_at: VerifiedAt;
  verifier_identity: VerifierIdentity;
}
/**
 * This interface was referenced by `ProceduralPolicy`'s JSON-Schema
 * via the `definition` "ValidityRange".
 */
export interface ValidityRange1 {
  branch_scope: BranchScope;
  valid_from_commit: ValidFromCommit;
  valid_to_commit?: ValidToCommit;
}
