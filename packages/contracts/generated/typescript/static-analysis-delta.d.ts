/* Generated from static-analysis-delta.v1.json; do not edit. */

export type BaselineFindings = number;
export type CandidateFindings = number;
export type NewFindings = number;
export type ResolvedFindings = number;

export interface StaticAnalysisDelta {
  baseline_findings: BaselineFindings;
  candidate_findings: CandidateFindings;
  new_findings: NewFindings;
  resolved_findings: ResolvedFindings;
}
