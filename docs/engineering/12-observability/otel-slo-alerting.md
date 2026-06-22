# OpenTelemetry, SLO and alerting

Version 1.0.0. Owner: Platform/SRE. The trace spine is `review.task` →
`workflow.run` → `worker.run` → `model.invoke`/`tool.invoke` →
`artifact.persist` → `verification.run` → `policy.evaluate`.

Trace attributes are allowlisted and bounded. Source, raw Prompt, credentials
and PII are rejected. IDs and hashes are trace-only correlation fields, never
metric labels. Metric labels are restricted to bounded enums such as outcome,
phase, Worker, strategy, severity and check kind. The application defaults to
100% head sampling so failures cannot be discarded before export. Collector
tail sampling retains errors, security and high-cost traces and selects 10% of
normal traces; forced retention also propagates to child spans.

Collector, dashboards, SLOs and alerts live under `deploy/observability/`.
Every alert declares severity, owner, threshold/window, suppression, runbook and
fault-drill case. The local debug exporter does not transmit telemetry outside
the test environment.
