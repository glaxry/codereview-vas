# Prompt Assets Instructions

## Rules

- Every production prompt is referenced by stable ID and semantic version.
- Keep templates, manifest metadata, schemas, and evaluation cases in the same change.
- Clearly delimit trusted policy, trusted tool facts, untrusted repository content, and untrusted user/PR text.
- Never embed secrets, environment-specific paths, or provider credentials.
- A/B assignment must be stable across retries for the same task.
- Do not change expected Golden outputs solely to make a prompt revision pass.
- Major output-semantic changes require a contract version review.

## Required verification

- Prompt manifest validation.
- Structured-output schema tests.
- Offline paired regression suite.
- Prompt-injection suite.
- Cost and latency comparison against the accepted baseline.