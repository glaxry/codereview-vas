# D07 Phase 1 API and OpenAPI

- OpenAPI: `apps/api/openapi.json`
- Generated TypeScript: `apps/api/generated/typescript/openapi.d.ts`
- Generated Python: `apps/api/generated/python/`
- Application: `codereview_mas_api:create_app`

The API exposes review creation/query/retry/cancellation, Issue decisions,
Patch/Verification read views, report and authorized Artifact reads, signed
GitHub Webhook ingestion, health/readiness/version and SSE event views. Bearer
authentication and `X-Tenant-ID` scope every review route; token tenant binding,
closed roles, fixed-window rate limiting and hash-only audit subjects are
enforced before state access.
`Idempotency-Key` is required for creation; reuse with an identical body returns
the original task, while reuse with a different body returns HTTP 409.

The create contract contains repository ID and base/head SHA, never a host path
or clone URL. The API package has no dependency on Git, Change Intelligence or
Workflow packages. External Workers publish completed projections through the
store boundary. Report publication validates both report Artifact bodies before
appending the completed event.

SSE emits `id`, `event` and JSON `data`. `after` and `Last-Event-ID` resume after
the named persistent event; disagreement is rejected and an expired/unknown
cursor returns 404. Returned batches contain no duplicate visible events and end
with a heartbeat comment.

```powershell
uv run python -m tools.generate_openapi --check
npm run openapi:check
uv run python -m tools.check_openapi_python_client
uv run pytest tests/contract/api tests/integration/api -q
```
