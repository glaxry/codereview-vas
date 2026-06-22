# Cost and capacity model

Version 1.0.0. Owner: Platform/FinOps.

The model recomputes model input/output tokens, sandbox and static compute,
scanning, storage, telemetry, egress and idle warm-pool cost from dated unit
prices. `phase5-local-measurements.json` contains ten observed deny-network
container cold-start/compute samples (436–826 ms) collected from the pinned
Phase 3 image on Docker Desktop, plus three explicitly `assumed` planning
shapes for model, verification and scanning cost. No paid provider was called.
Unit prices are planning assumptions dated 2026-06-21. Zero-valued egress and
warm-pool inputs mean those facilities were not used locally, not that
production cost is free.

P50/P95 use nearest-rank percentiles over measured samples only; assumed shapes
remain visible in the component estimates but cannot influence measured
percentiles. Current local policy limits two concurrent
tasks per tenant, eight system-wide, degrades at queue depth 20, rejects at 50,
and rejects estimates above 2,500,000 micro-USD. These are readiness defaults,
not production capacity claims. Production thresholds require load tests on the
authorized target environment.
