from pathlib import Path

from codereview_mas_api import ReviewControlStore, create_app
from codereview_mas_artifacts import LocalArtifactStore
from codereview_mas_contracts.ids import RepositoryId, TaskId, TenantId
from fastapi.testclient import TestClient

from tests.helpers.git_fixture import create_pr_repository
from tests.integration.workflow.test_review_slice import NOW, _hypotheses, _run, _workflow
from tools.sample_contracts import CREATE_REVIEW

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures" / "python_pr"


def test_git_diff_to_api_report_vertical_slice(tmp_path: Path) -> None:
    repository, base_sha, head_sha = create_pr_repository(tmp_path / "fixture", FIXTURES / "defect")
    tenant_id = TenantId.new()
    repository_id = RepositoryId.new()
    store = ReviewControlStore(LocalArtifactStore(tmp_path / "artifacts"))
    client = TestClient(create_app(store))
    payload = CREATE_REVIEW.model_copy(
        update={
            "repository_id": repository_id,
            "base_sha": base_sha,
            "head_sha": head_sha,
        }
    ).model_dump(mode="json")
    headers = {
        "Authorization": "Bearer phase1-local-test-token",
        "X-Tenant-ID": str(tenant_id),
        "Idempotency-Key": "e2e:defect:0001",
    }
    accepted = client.post("/api/v2/reviews", headers=headers, json=payload)
    task_id = TaskId.model_validate(accepted.json()["task_id"])
    workflow, _ = _workflow(tmp_path, _hypotheses(tenant_id, task_id))
    result = _run(
        workflow,
        repository,
        base_sha,
        head_sha,
        tenant_id,
        task_id,
        repository_id,
    )
    store.publish_report(
        tenant_id=tenant_id,
        task_id=task_id,
        report=result.report,
        now=NOW,
    )

    issues = client.get(f"/api/v2/reviews/{task_id}/issues", headers=headers)
    report = client.get(f"/api/v2/reviews/{task_id}/report", headers=headers)
    events = client.get(f"/api/v2/reviews/{task_id}/events", headers=headers)

    assert accepted.status_code == 202
    assert issues.status_code == 200
    assert issues.json()["issues"][0]["location"]["path"] == "src/auth.py"
    assert issues.json()["issues"][0]["evidence"][0]["artifact"]["content_hash"]
    assert report.status_code == 200
    assert events.text.count("event: codereview.task.created.v1") == 1
    assert events.text.count("event: codereview.task.completed.v1") == 1
