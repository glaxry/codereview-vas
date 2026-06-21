import json

from tools.check_sandbox_baseline import DOCKERFILE, ROOT, validate_static


def test_d05_static_sandbox_profile_is_deny_by_default() -> None:
    validate_static()


def test_d05_image_applies_available_security_updates() -> None:
    dockerfile = DOCKERFILE.read_text(encoding="utf-8")
    assert "apt-get upgrade --yes --no-install-recommends" in dockerfile
    assert "rm -rf /var/lib/apt/lists/*" in dockerfile


def test_d05_supply_chain_requires_executable_attestations() -> None:
    policy = json.loads((ROOT / "deploy/sandbox/supply-chain.json").read_text(encoding="utf-8"))
    assert policy["required_attestations"] == [
        "sbom-spdx-json",
        "vulnerability-scan",
        "signature",
    ]
    assert policy["attestation_command"] == "python -m tools.generate_sandbox_attestations"
