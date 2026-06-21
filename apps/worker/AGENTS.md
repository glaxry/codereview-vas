# Worker Implementation Instructions

## Scope

Workers consume versioned commands and produce versioned events plus immutable artifacts.

## Rules

- Implement only the permissions and tools declared by the worker contract.
- Validate the command before any side effect.
- Claim or check the idempotency key before executing retry-sensitive work.
- Persist referenced artifacts before publishing completion events.
- Distinguish domain failure from infrastructure failure.
- Implement heartbeat, cancellation, deadline, and late-result behavior.
- Retries must not duplicate artifacts, database rows, comments, or external actions.
- Do not access control-plane credentials from execution workers.
- Emit trace attributes without source code, prompts, or secrets.

## Required tests

- Successful command.
- Duplicate command delivery.
- Cancellation before and during execution.
- Lease expiry and late completion.
- Retryable and non-retryable errors.
- Artifact-write success followed by event-publish failure.