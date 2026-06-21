/* Generated from memory-verification.v1.json; do not edit. */

/**
 * Immutable artifacts that support the verification decision.
 *
 * @minItems 1
 * @maxItems 32
 */
export type EvidenceArtifacts = [ArtifactRef, ...ArtifactRef[]];
/**
 * This interface was referenced by `MemoryVerification`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `MemoryVerification`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `MemoryVerification`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `MemoryVerification`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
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
 * This interface was referenced by `MemoryVerification`'s JSON-Schema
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
 * This interface was referenced by `MemoryVerification`'s JSON-Schema
 * via the `definition` "MemoryVerificationMethod".
 */
export type MemoryVerificationMethod1 =
  | "deterministic_tool"
  | "fail_to_pass"
  | "human_confirmation"
  | "repeated_procedure";
/**
 * This interface was referenced by `MemoryVerification`'s JSON-Schema
 * via the `definition` "MemoryVerificationStatus".
 */
export type MemoryVerificationStatus1 = "unverified" | "verified" | "rejected";

export interface MemoryVerification {
  evidence_artifacts: EvidenceArtifacts;
  method: MemoryVerificationMethod;
  source_kind: MemorySourceKind;
  status: MemoryVerificationStatus;
  verified_at: VerifiedAt;
  verifier_identity: VerifierIdentity;
}
/**
 * This interface was referenced by `MemoryVerification`'s JSON-Schema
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
