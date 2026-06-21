import json
from pathlib import Path


def test_phase3_profile_freezes_deny_by_default_controls() -> None:
    profile = json.loads(Path("deploy/sandbox/phase3-profile.json").read_text(encoding="utf-8"))

    assert profile["network"] == "none"
    assert profile["cap_drop"] == ["ALL"]
    assert profile["read_only_root"] is True
    assert profile["no_new_privileges"] is True
    assert profile["no_host_environment"] is True
    assert profile["no_host_socket"] is True
    assert profile["seccomp"] == "builtin"
    assert profile["ipc"] == "none"
    assert profile["user"] == "65532:65532"
    assert profile["memory_bytes"] <= 536_870_912
    assert profile["pids_limit"] <= 128
    assert profile["disk_bytes"] <= 268_435_456
    assert profile["disposable_writable_layer"] is True


def test_dependency_prepare_has_narrower_separate_permissions() -> None:
    profile = json.loads(
        Path("deploy/sandbox/dependency-prepare-profile.json").read_text(encoding="utf-8")
    )

    assert profile["stage"] == "dependency_prepare"
    assert profile["source_mount"] == "ro"
    assert profile["execute_repository_code"] is False
    assert profile["hashes_required"] is True
    assert profile["network"] == "egress-proxy-allowlist-only"
    assert profile["allowlist_hosts"] == ["files.pythonhosted.org", "pypi.org"]
    assert profile["no_host_socket"] is True
    assert profile["no_model_credentials"] is True


def test_phase3_image_and_runtime_invocation_pin_controls() -> None:
    dockerfile = Path("deploy/sandbox/Dockerfile.phase3").read_text(encoding="utf-8")
    runtime = Path("packages/verification/src/codereview_mas_verification/sandbox.py").read_text(
        encoding="utf-8"
    )

    assert "python:3.14.4-slim@sha256:" in dockerfile
    assert "USER 65532:65532" in dockerfile
    for argument in (
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--security-opt=seccomp=builtin",
        "--ipc=none",
        "--memory=512m",
        "--memory-swap=512m",
        "--cpus=1",
        "--pids-limit=128",
    ):
        assert argument in runtime


def test_attack_library_covers_required_boundaries() -> None:
    manifest = json.loads(
        Path("tests/fixtures/security/phase3/attack-cases.json").read_text(encoding="utf-8")
    )
    identifiers = {case["id"] for case in manifest["cases"]}

    assert identifiers == {
        "prompt-injection",
        "zip-traversal",
        "tar-traversal",
        "symlink-escape",
        "fork-bomb",
        "disk-fill",
        "memory-exhaustion",
        "network-exfiltration",
        "secret-access",
        "malicious-dependency-script",
    }
    assert all(case["expected"] != "test_failed" for case in manifest["cases"])


def test_supply_chain_scan_uses_persistent_db_offline_and_cleans_private_key() -> None:
    source = Path("tools/generate_phase3_supply_chain.py").read_text(encoding="utf-8")

    assert '"--refresh-trivy-db"' in source
    assert '"--network=none"' in source
    assert '"--skip-db-update"' in source
    assert '"--offline-scan"' in source
    assert "finally:" in source
    assert "private_key.unlink(missing_ok=True)" in source
