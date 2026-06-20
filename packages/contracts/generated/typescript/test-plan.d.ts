/* Generated from test-plan.v1.json; do not edit. */

/**
 * @minItems 1
 * @maxItems 64
 */
export type Commands = [string, ...string[]];
export type TimeoutSeconds = number;

export interface TestPlan {
  commands: Commands;
  timeout_seconds: TimeoutSeconds;
}
