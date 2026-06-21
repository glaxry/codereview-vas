import json
from pathlib import Path


def test_phase2_profile_preserves_d05_denials() -> None:
    profile = json.loads(Path("deploy/sandbox/phase2-profile.json").read_text(encoding="utf-8"))

    assert profile["network"] == "none"
    assert profile["cap_drop"] == ["ALL"]
    assert profile["read_only_root"] is True
    assert profile["no_new_privileges"] is True
    assert profile["no_host_environment"] is True
    assert profile["user"] == "65532:65532"
    assert profile["memory_bytes"] <= 536_870_912
    assert profile["pids_limit"] <= 128


def test_phase2_image_pins_python_and_verification_tools() -> None:
    dockerfile = Path("deploy/sandbox/Dockerfile.phase2").read_text(encoding="utf-8")

    assert "python:3.14.4-slim@sha256:" in dockerfile
    assert "pytest==9.1.1" in dockerfile
    assert "coverage==7.14.1" in dockerfile
    assert "ruff==0.15.18" in dockerfile
    assert "USER 65532:65532" in dockerfile
