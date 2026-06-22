# Fault drills

Owner: Platform SRE. Version: 1.0.0.

The local suite covers Worker crash, message backlog, PostgreSQL outage,
Artifact outage, bad Prompt/model output and vulnerable sandbox image. Every
record includes hypothesis, injection, expected/observed behavior, recovery
time and action items. Injection is fixture-only. Production fault injection,
external alert delivery and real service disruption require separate approval.
