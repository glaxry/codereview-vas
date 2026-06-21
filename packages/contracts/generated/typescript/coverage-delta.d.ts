/* Generated from coverage-delta.v1.json; do not edit. */

export type ChangedBranches = number;
export type ChangedLines = number;
export type CoveredChangedBranches = number;
export type CoveredChangedLines = number;
export type DiffBranchCoverage = number;
export type DiffLineCoverage = number;
export type TotalCoverageDelta = number;

export interface CoverageDelta {
  changed_branches: ChangedBranches;
  changed_lines: ChangedLines;
  covered_changed_branches: CoveredChangedBranches;
  covered_changed_lines: CoveredChangedLines;
  diff_branch_coverage: DiffBranchCoverage;
  diff_line_coverage: DiffLineCoverage;
  total_coverage_delta: TotalCoverageDelta;
}
