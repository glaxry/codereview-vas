# Report Worker contract

## Purpose / non-goals

Render accepted grounded Issues into deterministic JSON and Markdown reports.
It does not access a repository, call a model, modify code or write memory.

- Command: `BuildReportCommand`.
- Input: judgement Artifact and report version.
- Outputs: JSON and Markdown `REPORT` Artifacts.
- Permissions: Artifact read/write only; network denied; no shell or secrets.
- Timeout: 60 seconds; heartbeat 30 seconds; one attempt for invalid input.

Each report includes tenant/task/repository, base/head SHA and workflow, policy,
Prompt, model, tool and commit provenance. Each Issue links to immutable evidence.
Duplicate delivery returns identical Artifact references.
