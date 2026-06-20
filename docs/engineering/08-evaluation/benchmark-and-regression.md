# D08 Phase 0 离线评测

- 状态：Skeleton implemented
- Owner：Maintainer / D08 evaluation owner
- Suite：`phase0-smoke` 1.0.0

数据集包含 20 个确定性合成 case，其中 5 个经 reviewer 确认为 no-defect。每个
case 记录 commit pair、change type、ground truth、测试语义、annotator/reviewer、
license 和敏感数据检查。固定 seed 为 `20260620`。

fixture baseline 的 TP/FP/FN 为 12/3/3，precision 和 recall 均为 0.8，
false-positive rate 为 0.2，clean-PR FPR 为 0.4。该结果只证明指标计算和回归
机制可复现，不代表 CodeReview-MAS 或任何模型的质量。provenance 明确记录
`no-model-fixture`、费用 0 和延迟 0。

```powershell
python -m uv run python -m tools.generate_eval_fixtures --check
python -m uv run python -m evals.runner --suite smoke
python -m uv run pytest tests/unit/evals tests/contract/evals -q
```

后续接入真实模型前，必须单独批准 provider 依赖、数据授权、预算和网络边界。
