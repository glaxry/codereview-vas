# Phase 5 alert response

Owner: Platform/SRE. Version: 1.0.0. This runbook is exercised only with local
or disposable test fixtures unless production incident authority is granted.

1. Identify the alert ID, affected tenant count and first failing trace. Do not
   copy source, Prompt text, credentials or PII into the incident record.
2. Correlate `task.id` from trace to immutable event and Artifact references.
3. Apply the alert-specific action: availability/heartbeat uses the Worker
   crash drill; queue uses backpressure; projection uses PostgreSQL recovery;
   DLQ and quality use bad-model isolation; sandbox uses image quarantine; cost
   uses budget rejection.
4. Suppress only the duplicate symptom for the configured suppression period.
   Never suppress security findings or remove RLS/sandbox controls.
5. Record owner, start/end time, actual recovery, evidence hashes, gaps and
   action items. Production rollback or notification requires separate approval.
