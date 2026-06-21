import hashlib
import hmac
from datetime import UTC, datetime
from pathlib import Path

from codereview_mas_api import (
    ApiPrincipal,
    ApiSecurityConfig,
    ReviewControlStore,
    create_app,
)
from codereview_mas_artifacts import LocalArtifactStore
from codereview_mas_contracts.enums import ArtifactKind, Sensitivity, TaskStatus
from codereview_mas_contracts.ids import ReportId, TaskId, TenantId
from codereview_mas_contracts.phase1 import ReviewReport
from fastapi.testclient import TestClient

from tools.sample_contracts import (
    CREATE_REVIEW,
    REPORT,
)

ROOT = Path(__file__).resolve().parents[3]


def _headers(tenant_id: TenantId, key: str = "fixture:create:0001") -> dict[str, str]:
    return {
        "Authorization": "Bearer phase1-local-test-token",
        "X-Tenant-ID": str(tenant_id),
        "Idempotency-Key": key,
    }


def test_create_is_idempotent_and_body_conflicts_are_rejected() -> None:
    tenant_id = TenantId.new()
    store = ReviewControlStore()
    client = TestClient(create_app(store))
    payload = CREATE_REVIEW.model_dump(mode="json")

    first = client.post("/api/v2/reviews", headers=_headers(tenant_id), json=payload)
    duplicate = client.post("/api/v2/reviews", headers=_headers(tenant_id), json=payload)
    changed = dict(payload)
    changed["head_sha"] = "e" * 40
    conflict = client.post("/api/v2/reviews", headers=_headers(tenant_id), json=changed)

    assert first.status_code == 202
    assert duplicate.json() == first.json()
    assert conflict.status_code == 409
    assert conflict.headers["content-type"].startswith("application/problem+json")
    assert conflict.json()["code"] == "IDEMPOTENCY_CONFLICT"
    assert store.audit_records()
    assert "phase1-local-test" not in store.audit_records()[0].subject_hash


def test_sse_resume_has_no_duplicate_visible_events() -> None:
    tenant_id = TenantId.new()
    client = TestClient(create_app())
    created = client.post(
        "/api/v2/reviews",
        headers=_headers(tenant_id),
        json=CREATE_REVIEW.model_dump(mode="json"),
    ).json()
    task_id = created["task_id"]
    initial = client.get(f"/api/v2/reviews/{task_id}/events", headers=_headers(tenant_id))
    first_event_id = next(
        line.removeprefix("id: ") for line in initial.text.splitlines() if line.startswith("id: ")
    )
    cancelled = client.post(
        f"/api/v2/reviews/{task_id}:cancel",
        headers=_headers(tenant_id),
        json={"reason": "fixture cancellation"},
    )
    resumed = client.get(
        f"/api/v2/reviews/{task_id}/events",
        headers={**_headers(tenant_id), "Last-Event-ID": first_event_id},
    )
    resumed_after_query = client.get(
        f"/api/v2/reviews/{task_id}/events?after={first_event_id}",
        headers=_headers(tenant_id),
    )

    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert resumed.text.count("event: codereview.task.cancelled.v1") == 1
    assert "event: codereview.task.created.v1" not in resumed.text
    assert resumed_after_query.text == resumed.text


def test_external_report_projection_is_queryable_without_api_execution(tmp_path: Path) -> None:
    tenant_id = TenantId.new()
    artifacts = LocalArtifactStore(tmp_path / "artifacts")
    json_artifact = artifacts.put_json(
        tenant_id=tenant_id,
        kind=ArtifactKind.REPORT,
        sensitivity=Sensitivity.INTERNAL,
        value={"issues": []},
    )
    markdown_artifact = artifacts.put_bytes(
        tenant_id=tenant_id,
        kind=ArtifactKind.REPORT,
        media_type="text/markdown",
        sensitivity=Sensitivity.INTERNAL,
        content=b"# Review\n",
    )
    store = ReviewControlStore(artifacts)
    client = TestClient(create_app(store))
    response = client.post(
        "/api/v2/reviews",
        headers=_headers(tenant_id),
        json=CREATE_REVIEW.model_dump(mode="json"),
    )
    task_id = TaskId.model_validate(response.json()["task_id"])
    report = ReviewReport(
        report_id=ReportId.new(),
        tenant_id=tenant_id,
        task_id=task_id,
        repository_id=REPORT.repository_id,
        base_sha=REPORT.base_sha,
        head_sha=REPORT.head_sha,
        generated_at=datetime(2026, 6, 20, 10, 0, tzinfo=UTC),
        issues=(),
        provenance=REPORT.provenance,
        json_artifact=json_artifact,
        markdown_artifact=markdown_artifact,
    )
    store.publish_report(
        tenant_id=tenant_id,
        task_id=task_id,
        report=report,
        now=datetime(2026, 6, 20, 10, 1, tzinfo=UTC),
    )

    task = client.get(f"/api/v2/reviews/{task_id}", headers=_headers(tenant_id))
    issues = client.get(f"/api/v2/reviews/{task_id}/issues", headers=_headers(tenant_id))
    report_response = client.get(f"/api/v2/reviews/{task_id}/report", headers=_headers(tenant_id))

    assert task.json()["status"] == TaskStatus.COMPLETED
    assert issues.json()["issues"] == []
    assert report_response.status_code == 200
    assert report.json_artifact is not None
    assert (
        report_response.json()["json_report"]["content_hash"] == report.json_artifact.content_hash
    )
    downloaded = client.get(
        f"/api/v2/artifacts/{json_artifact.artifact_id}", headers=_headers(tenant_id)
    )
    assert downloaded.status_code == 200
    assert downloaded.json() == {"issues": []}


def test_authentication_tenant_binding_and_rate_limit() -> None:
    tenant_id = TenantId.new()
    other_tenant = TenantId.new()
    config = ApiSecurityConfig(
        bearer_tokens=(
            (
                "scoped-token",
                ApiPrincipal(
                    subject="scoped-user",
                    tenant_id=tenant_id,
                    roles=frozenset({"review:read"}),
                ),
            ),
        ),
        webhook_secret=b"secret",
        requests_per_minute=1,
    )
    client = TestClient(create_app(security_config=config))

    unauthenticated = client.get("/api/v2/reviews/missing", headers={"X-Tenant-ID": str(tenant_id)})
    forbidden_tenant = client.get(
        "/api/v2/reviews/missing",
        headers={"Authorization": "Bearer scoped-token", "X-Tenant-ID": str(other_tenant)},
    )
    rate_limited = client.get(
        "/api/v2/reviews/missing",
        headers={"Authorization": "Bearer scoped-token", "X-Tenant-ID": str(tenant_id)},
    )

    assert unauthenticated.status_code == 401
    assert forbidden_tenant.status_code == 403
    assert rate_limited.status_code == 429


def test_signed_webhook_is_duplicate_safe() -> None:
    tenant_id = TenantId.new()
    secret = b"webhook-secret"
    config = ApiSecurityConfig.local_test()
    config = ApiSecurityConfig(
        bearer_tokens=config.bearer_tokens,
        webhook_secret=secret,
    )
    client = TestClient(create_app(security_config=config))
    body = CREATE_REVIEW.model_dump_json().encode()
    signature = "sha256=" + hmac.new(secret, body, hashlib.sha256).hexdigest()
    headers = {
        "Content-Type": "application/json",
        "X-Tenant-ID": str(tenant_id),
        "X-GitHub-Delivery": "delivery-001",
        "X-Hub-Signature-256": signature,
    }

    first = client.post("/api/v2/webhooks/github", headers=headers, content=body)
    duplicate = client.post("/api/v2/webhooks/github", headers=headers, content=body)
    invalid = client.post(
        "/api/v2/webhooks/github",
        headers={**headers, "X-Hub-Signature-256": "sha256=" + "0" * 64},
        content=body,
    )

    assert first.status_code == 200
    assert first.json()["duplicate"] is False
    assert duplicate.json()["duplicate"] is True
    assert invalid.status_code == 401
