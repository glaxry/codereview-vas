# D06 Prompt manifest and Phase 1 invocation

- 状态：Phase 1 implemented for offline fake-provider review
- Owner：Maintainer / D06 model-gateway owner
- Manifest：`prompts/manifest.yaml`

每个 prompt entry 必须有稳定 ID、SemVer、owner、input/output JSON Schema、模板
路径、模板 SHA-256、兼容 model profiles、eval suite 和 lifecycle status。所有路径
必须是仓库相对路径且不能遍历出仓库。

模板明确标注 system instructions 与 untrusted repository content 的边界。
`review.correctness.python@1.0.0` 接收 `ReviewPromptInput` 并只输出
`ReviewHypothesisBatch`。模型无权发布 Issue 或触发工具。

`ModelGateway` 解析 model profile、执行 token/cost 预算、验证结构化输出并记录
Prompt/模型/输入输出哈希、token、成本和延迟。Gate 只使用
`StaticFakeProvider`，不读取 `.env` 或调用付费模型。

模板或 schema 变化后需要更新 SemVer、hash 和离线回归；不能通过静默修改
Golden expected results 让新 prompt 通过。

```powershell
python -m uv run python -m tools.validate_prompt_manifest
python -m uv run pytest tests/contract/prompts -q
```

Task assignment uses a stable hash of the task key across active versions, so
retries cannot change experiment groups. Replay resolves the recorded Prompt ID
and exact semantic version from the retained manifest; a missing retained
template is an explicit failure.
