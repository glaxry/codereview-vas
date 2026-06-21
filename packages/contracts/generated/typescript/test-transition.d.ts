/* Generated from test-transition.v1.json; do not edit. */

/**
 * This interface was referenced by `TestTransition`'s JSON-Schema
 * via the `definition` "CheckStatus".
 */
export type CheckStatus = "passed" | "failed" | "skipped" | "error" | "suspected_flaky";
/**
 * This interface was referenced by `TestTransition`'s JSON-Schema
 * via the `definition` "TestSemantic".
 */
export type TestSemantic = "fail_to_pass" | "pass_to_pass" | "new_behavior";
export type TestId = string;

export interface TestTransition {
  base_status: CheckStatus;
  candidate_status: CheckStatus;
  semantic: TestSemantic;
  test_id: TestId;
}
