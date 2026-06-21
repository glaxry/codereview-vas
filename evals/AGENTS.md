# Evaluation Instructions

## Rules

- Treat an entire PR/task as the statistical sampling unit unless the metric explicitly requires another unit.
- Keep dataset manifests, source licenses, expected labels, and evaluator versions immutable after release.
- Report sample size, point estimate, confidence interval, model, prompt, policy, toolchain, and random seed.
- Use paired comparisons for the same examples across versions.
- Include no-defect PRs; do not optimize recall by tolerating unbounded false positives.
- Never include secrets, proprietary code without authorization, or direct personal data.
- Changes to scoring semantics require a new evaluator version and recalculated baseline.

## Required verification

- Metric unit tests against hand-calculated fixtures.
- Reproducible bootstrap confidence intervals.
- Dataset schema and duplicate checks.
- Golden smoke run with fixed seed.
