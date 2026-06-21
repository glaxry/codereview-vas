/* Generated from candidate-score.v1.json; do not edit. */

/**
 * This interface was referenced by `CandidateScore`'s JSON-Schema
 * via the `definition` "CandidateId".
 */
export type CandidateId = string;
export type HardGatePassed = boolean;
export type Rank = number | null;
/**
 * @minItems 1
 * @maxItems 32
 */
export type Reasons = [string, ...string[]];
export type ScoreMicropoints = number | null;

export interface CandidateScore {
  candidate_id: CandidateId;
  hard_gate_passed: HardGatePassed;
  rank?: Rank;
  reasons: Reasons;
  score_micropoints?: ScoreMicropoints;
}
