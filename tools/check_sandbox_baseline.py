"""Validate static D05 policy and optionally exercise local Docker isolation."""

import argparse
import json
import subprocess
from pathlib import Path
from typing import cast

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "deploy" / "sandbox" / "phase1-profile.json"
DOCKERFILE = ROOT / "deploy" / "sandbox" / "Dockerfile.phase1"
SUPPLY_CHAIN = ROOT / "deploy" / "sandbox" / "supply-chain.json"


def _run(*args: str, timeout_seconds: int | None = None) -> str:
    return subprocess.run(
        args,
        check=True,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
    ).stdout.strip()


def validate_static() -> None:
    profile = cast(dict[str, object], json.loads(PROFILE.read_text(encoding="utf-8")))
    assert profile["user"] == "65532:65532"
    assert profile["network"] == "none"
    assert profile["read_only_root"] is True
    assert profile["no_new_privileges"] is True
    assert profile["cap_drop"] == ["ALL"]
    assert int(cast(int, profile["pids_limit"])) <= 64
    dockerfile = DOCKERFILE.read_text(encoding="utf-8")
    assert "@sha256:" in dockerfile
    assert "apt-get upgrade --yes --no-install-recommends" in dockerfile
    assert "rm -rf /var/lib/apt/lists/*" in dockerfile
    assert "USER 65532:65532" in dockerfile
    supply_chain = cast(dict[str, object], json.loads(SUPPLY_CHAIN.read_text(encoding="utf-8")))
    assert supply_chain["required_attestations"] == [
        "sbom-spdx-json",
        "vulnerability-scan",
        "signature",
    ]
    assert supply_chain["attestation_command"] == ("python -m tools.generate_sandbox_attestations")


def validate_runtime(require_rootless_engine: bool) -> None:
    options = json.loads(_run("docker", "info", "--format", "{{json .SecurityOptions}}"))
    rootless = any("rootless" in str(option) for option in options)
    if require_rootless_engine and not rootless:
        raise RuntimeError("Docker engine does not advertise rootless mode")
    tag = "codereview-mas-phase1-sandbox:local"
    _run("docker", "build", "-q", "-f", str(DOCKERFILE), "-t", tag, str(ROOT))
    assertions = """
import os
from pathlib import Path

assert os.getuid() == 65532
status = Path('/proc/self/status').read_text(encoding='utf-8')
assert 'CapEff:\\t0000000000000000' in status
assert 'NoNewPrivs:\\t1' in status
assert sorted(os.listdir('/sys/class/net')) == ['lo']
assert Path('/sys/fs/cgroup/memory.max').read_text().strip() == '268435456'
assert Path('/sys/fs/cgroup/pids.max').read_text().strip() == '64'
quota, period = Path('/sys/fs/cgroup/cpu.max').read_text().split()
assert quota != 'max' and int(quota) <= int(period)
workspace = os.statvfs('/workspace')
assert workspace.f_blocks * workspace.f_frsize <= 64 * 1024 * 1024
try:
    Path('/root-write-must-fail').write_text('forbidden', encoding='utf-8')
except OSError:
    pass
else:
    raise AssertionError('root filesystem is writable')
print(os.getuid())
"""
    output = _run(
        "docker",
        "run",
        "--rm",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=64",
        "--memory=256m",
        "--cpus=1",
        "--user=65532:65532",
        "--tmpfs=/tmp:rw,noexec,nosuid,size=16m",
        "--tmpfs=/workspace:rw,noexec,nosuid,size=64m",
        tag,
        assertions,
        timeout_seconds=60,
    )
    assert output.splitlines()[-1] == "65532"
    print(f"container restrictions: PASS; daemon rootless: {rootless}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", action="store_true")
    parser.add_argument("--require-rootless-engine", action="store_true")
    args = parser.parse_args()
    validate_static()
    if args.runtime:
        try:
            validate_runtime(args.require_rootless_engine)
        except RuntimeError as error:
            print(f"sandbox baseline: FAIL: {error}")
            return 1
    print("sandbox baseline: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
