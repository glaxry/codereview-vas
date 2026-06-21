# D08 Phase 2 Patch comparison

`phase2-smoke` contains exactly one case for each required class: repairable,
non-applicable, regression, pre-existing baseline failure and insufficient
evidence. The checked-in comparison reports outcome accuracy, mean fixture
latency, model cost, policy version and verifier image digest. It is an offline
deterministic regression set; model cost is zero and it does not claim
production quality or latency.

```powershell
python -m uv run python -m evals.runner --suite phase2-smoke
```
