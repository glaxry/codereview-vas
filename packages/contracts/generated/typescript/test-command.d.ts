/* Generated from test-command.v1.json; do not edit. */

/**
 * @minItems 1
 * @maxItems 64
 */
export type Argv = [string, ...string[]];
export type CommandId = string;
/**
 * This interface was referenced by `TestCommand`'s JSON-Schema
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
 * This interface was referenced by `TestCommand`'s JSON-Schema
 * via the `definition` "TestSemantic".
 */
export type TestSemantic = "fail_to_pass" | "pass_to_pass" | "new_behavior";
export type TimeoutSeconds = number;
export type WorkingDirectory = string;

export interface TestCommand {
  argv: Argv;
  command_id: CommandId;
  kind: CheckKind;
  semantic?: TestSemantic | null;
  timeout_seconds: TimeoutSeconds;
  working_directory?: WorkingDirectory;
}
