/* Generated from test-plan.v1.json; do not edit. */

export type BaseSha = string;
/**
 * @minItems 1
 * @maxItems 64
 */
export type Commands = [TestCommand, ...TestCommand[]];
/**
 * @minItems 1
 * @maxItems 64
 */
export type Argv = [string, ...string[]];
export type CommandId = string;
/**
 * This interface was referenced by `TestPlan`'s JSON-Schema
 * via the `definition` "CheckKind".
 */
export type CheckKind =
  | "patch_apply"
  | "syntax"
  | "build"
  | "static_analysis"
  | "existing_tests"
  | "regression_tests"
  | "coverage"
  | "diff_coverage"
  | "dependency_scan"
  | "secret_scan"
  | "sbom"
  | "static_security"
  | "touched_mutation"
  | "property_test"
  | "differential_test"
  | "flaky_rerun";
/**
 * This interface was referenced by `TestPlan`'s JSON-Schema
 * via the `definition` "TestSemantic".
 */
export type TestSemantic = "fail_to_pass" | "pass_to_pass" | "new_behavior";
export type TimeoutSeconds = number;
export type WorkingDirectory = string;
export type PlanVersion = string;
export type PolicyVersion = string;
/**
 * This interface was referenced by `TestPlan`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `TestPlan`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `TestPlan`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `TestPlan`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
export type TimeoutSeconds1 = number;

export interface TestPlan {
  base_sha: BaseSha;
  commands: Commands;
  plan_version: PlanVersion;
  policy_version: PolicyVersion;
  regression_tests?: ArtifactRef | null;
  timeout_seconds: TimeoutSeconds1;
}
/**
 * This interface was referenced by `TestPlan`'s JSON-Schema
 * via the `definition` "TestCommand".
 */
export interface TestCommand {
  argv: Argv;
  command_id: CommandId;
  kind: CheckKind;
  semantic?: TestSemantic | null;
  timeout_seconds: TimeoutSeconds;
  working_directory?: WorkingDirectory;
}
/**
 * This interface was referenced by `TestPlan`'s JSON-Schema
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
