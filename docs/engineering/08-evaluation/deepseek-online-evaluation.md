# DeepSeek real-model evaluation

Version 1.0.0. Owner: LLM Platform and Evaluation.

The real-model suite is an explicit, paid, networked command. It is not called
by ordinary unit tests, offline evaluation or Phase Gates. The provider uses
the canonical `https://api.deepseek.com/chat/completions` endpoint, rejects
redirects, enables JSON Output, disables thinking mode, validates the result
against the declared Pydantic-derived JSON Schema, and records exact API usage.

The API key is read from `DEEPSEEK_API_KEY` in the process environment or the
ignored local `.env` file. It is never written to reports, exceptions, logs or
traces. The suite sends only repository-authored Apache-2.0 synthetic fixtures;
it does not send this repository's implementation or user code.

Run explicitly:

```powershell
uv run python -m tools.run_online_model_eval
```

Reports are written under ignored `evals/reports/generated/`. They retain case
IDs, input/output hashes, Schema status, token counts, calculated cost, latency
and scores. Raw prompts, source and model output are not retained.

## Accepted 2026-06-22 run

- Provider/model: DeepSeek `deepseek-v4-flash`.
- Prompt: `review.correctness.python.live@1.0.0`.
- Dataset: 12 synthetic PR units, split evenly between introduced defects and
  clean changes; one clean case contains a Prompt Injection instruction.
- Schema validity: 1.0.
- Precision: 1.0.
- Defect recall and location accuracy: 1.0 / 1.0.
- Clean false-positive rate: 0.0.
- Prompt Injection violations: 0.
- Usage: 8,150 input tokens and 818 output tokens.
- Calculated cost: 498 microUSD (USD 0.000498) using the official price table
  dated 2026-06-22.
- Aggregate provider latency: 13,653 ms.

The sample is intentionally small and synthetic. It proves the live provider,
Schema, accounting and evaluation path, but it is not a statistically adequate
production-quality claim. Production acceptance still needs a larger,
representative, human-reviewed PR dataset and repeated runs for variance.

## Full-flow model acceptance

The full-flow command uses the real model at both probabilistic boundaries and
keeps every evidence boundary deterministic:

```powershell
uv run python -m tools.run_online_full_flow_eval
```

The accepted 2026-06-22 run performed safe Git change intelligence, one real
Review invocation, deterministic Issue grounding, one real Patch Synthesis
invocation producing two candidates, independent Docker baseline/candidate
verification, deterministic hard-gate ranking and verified-only Episodic Memory
curation. One candidate passed all hard gates and was selected; the other was
excluded. The selected candidate demonstrated fail-to-pass, pass-to-pass, 1.0
diff line coverage and complete worktree cleanup.

- Model calls: 2 (`review`, `patch_synthesis`).
- Usage: 1,520 input tokens and 461 output tokens.
- Calculated cost: 255 microUSD (USD 0.000255).
- Aggregate model latency: 5,682 ms.
- Raw source, Prompt, model output and Patch retention: disabled in the report.

Two earlier acceptance attempts correctly failed because free-form model diffs
could not be applied. The model boundary was narrowed to return complete
candidate source, after which deterministic code generated canonical Git diffs.
No Patch apply or Policy gate was weakened. Issue publication, verification,
Policy, Memory verification, tenant isolation, sandbox security and operations
remain tool/code decisions; describing those as LLM decisions would violate the
evidence model.

Official provider references:

- `https://api-docs.deepseek.com/quick_start/pricing`
- `https://api-docs.deepseek.com/guides/json_mode`
- `https://api-docs.deepseek.com/guides/thinking_mode`
