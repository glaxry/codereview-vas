# Review Worker contract

## Purpose / non-goals

Transform a bounded `ReviewPromptInput` into `ReviewHypothesisBatch`. It cannot
publish `ReviewIssue`, access a repository path, execute code or invoke tools
requested by model output.

## Contract and artifacts

- Command: `ReviewContextCommand`.
- Inputs: Context Pack Artifact, strategy, model profile and Prompt ID/version.
- Output: hypothesis batch plus redacted invocation metadata Artifact.
- Permissions: Artifact read-only, model gateway allowlist only, no shell,
  workspace or long-term memory.

The gateway checks input/token/cost budgets before and after the call and
validates output against Pydantic-generated JSON Schema. Exhausted budgets are
inconclusive; invalid structured output is a typed failure. Maximum attempts are
two for transient gateway failures. Prompt, model, input/output hashes, token,
cost and latency metadata are recorded separately from source content.
