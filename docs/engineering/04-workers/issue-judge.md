# Issue Judge Worker contract

## Purpose / non-goals

Convert hypotheses into accepted, rejected or inconclusive judgements. Only an
accepted grounded judgement may carry a published `ReviewIssue`; model output
alone never crosses this boundary.

## Grounding policy

The claim must reference a Context Pack location that intersects a changed hunk.
The Judge creates immutable code evidence from the referenced Artifact, assigns
a stable fingerprint without line numbers and records a structured reason.
Unsupported locations and ungrounded claims are rejected.

- Command: `JudgeIssuesCommand`.
- Inputs: hypothesis and Context Pack Artifacts plus policy version.
- Output: `IssueJudgementBatch` Artifact.
- Permissions: Artifact read-only, network denied, no model, shell or repository.
- Timeout: 60 seconds; heartbeat 30 seconds; no retry for invalid/policy input.

Duplicate commands reuse the first judgement Artifact. Evidence is never
rewritten, and cancellation or lease expiry prevents a late Issue publication.
