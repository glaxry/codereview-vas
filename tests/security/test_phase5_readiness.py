import json
import zipfile
from pathlib import Path
from uuid import UUID

from codereview_mas_contracts.ids import TenantId
from codereview_mas_observability import AttributePolicy, TelemetryPolicyError
from codereview_mas_operations import restore_backup
from pytest import raises

from tools.check_phase5_readiness import ROOT, check


def test_trace_policy_rejects_source_prompt_pii_and_secret_like_values() -> None:
    for key in ("source.code", "prompt.text", "enduser.pii", "authorization"):
        with raises(TelemetryPolicyError):
            AttributePolicy.sanitize_trace({key: "untrusted content"})
    fake_secret = "sk" + "-example-secret-token-123456789"
    with raises(TelemetryPolicyError):
        AttributePolicy.sanitize_trace({"outcome": fake_secret})


def test_backup_restore_rejects_path_traversal(tmp_path: Path) -> None:
    archive = tmp_path / "malicious.zip"
    manifest = {
        "format_version": "1.0.0",
        "captured_at": "2026-06-21T12:00:00Z",
        "entries": [],
        "rpo_seconds": 0,
    }
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("manifest.json", json.dumps(manifest))
        bundle.writestr("../escape", b"blocked")
    with raises(ValueError, match="unsafe path"):
        restore_backup(archive=archive, destination=tmp_path / "restore", rto_target_seconds=5)
    assert not (tmp_path / "escape").exists()


def test_deployment_assets_remain_disabled_and_secret_free() -> None:
    assert "external_side_effects=false" in check()
    production = (ROOT / "deploy/production/config.example.yaml").read_text(encoding="utf-8")
    assert "deployment_enabled: false" in production
    assert "automatic_production_deploy: false" in production
    assert "runsc" in production


def test_tenant_identifiers_are_not_permitted_as_metric_labels() -> None:
    tenant = TenantId(UUID("00000000-0000-4000-8000-000000000701"))
    with raises(TelemetryPolicyError):
        AttributePolicy.sanitize_metric_labels({"tenant.id": str(tenant)})
