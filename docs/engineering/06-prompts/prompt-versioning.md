# D06 Phase 0 Prompt manifest

- 状态：Skeleton implemented
- Owner：Maintainer / D06 model-gateway owner
- Manifest：`prompts/manifest.yaml`

每个 prompt entry 必须有稳定 ID、SemVer、owner、input/output JSON Schema、模板
路径、模板 SHA-256、兼容 model profiles、eval suite 和 lifecycle status。所有路径
必须是仓库相对路径且不能遍历出仓库。

模板明确标注 system instructions 与 untrusted repository content 的边界。本阶段
模板只用于验证 manifest 和离线 fixture，不调用 provider SDK 或付费模型。

模板或 schema 变化后需要更新 SemVer、hash 和离线回归；不能通过静默修改
Golden expected results 让新 prompt 通过。

```powershell
python -m uv run python -m tools.validate_prompt_manifest
python -m uv run pytest tests/contract/prompts -q
```
