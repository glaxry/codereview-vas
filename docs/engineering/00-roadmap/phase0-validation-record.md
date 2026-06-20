# Phase 0 验证记录

- 日期：2026-06-20
- Runtime：Python 3.14.4
- Dependency manager：uv 0.11.23
- Database：PostgreSQL 16（Docker disposable instance）
- CI：`.github/workflows/phase0.yml`

## Gate 范围

Canonical gate 是：

```powershell
python -m uv run python -m tools.phase_gate
```

它依次检查 contract/eval 生成漂移、TypeScript、Markdown、格式、lint、mypy、
unit、contract、migration recovery、PostgreSQL integration/RLS、security、event
compatibility、Prompt manifest、eval smoke 和 Alembic head。

## 已验证结果

| 检查 | 结果 |
| --- | --- |
| D01 unit + contract | 29 passed |
| PostgreSQL migration + RLS | 5 passed |
| D03 unit + contract + integration | 10 passed |
| Prompt manifest | 2 passed |
| Eval smoke | 3 passed；baseline reproduced |
| Schema/Golden/TypeScript drift | passed |
| Full unit suite | 27 passed |
| Full contract suite | 36 passed |
| Full PostgreSQL integration suite | 13 passed |
| Security suite | 4 passed |
| Canonical Phase 0 Gate | passed |
| Alembic metadata drift | no operations detected |
| Phase 0 index plans | four intended indexes usable |
| Secret/eval PII scan | no high-confidence match |

完整结果也记录在 `PLANS.md` 的 Verification results。本文件不构成产品质量、
安全认证或生产就绪声明。
