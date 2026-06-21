/* Generated from validity-range.v1.json; do not edit. */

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

export interface ValidityRange {
  branch_scope: BranchScope;
  valid_from_commit: ValidFromCommit;
  valid_to_commit?: ValidToCommit;
}
