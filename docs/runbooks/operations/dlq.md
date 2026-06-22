# DLQ operations

Owner: Messaging SRE. Version: 1.0.0.

Inspect, replay and discard are tenant-scoped, require actor, reason and an
idempotency key, and append an audit record. Replay is permitted only after the
underlying dependency or contract failure is corrected. Discard requires a
documented non-recoverable reason and retained payload Artifact hash. Never edit
or execute a DLQ payload during inspection.
