"""Build and negatively test the Phase 3 Docker Desktop sandbox boundary."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

from codereview_mas_contracts import CheckKind, TestCommand
from codereview_mas_verification import DockerSandbox

IMAGE = "codereview-mas-verifier:phase3"
BASE_FLAGS = (
    "--rm",
    "--network=none",
    "--read-only",
    "--cap-drop=ALL",
    "--security-opt=no-new-privileges",
    "--security-opt=seccomp=builtin",
    "--ipc=none",
    "--user=65532:65532",
    "--memory=512m",
    "--memory-swap=512m",
    "--cpus=1",
    "--pids-limit=128",
    "--ulimit=nofile=256:256",
    "--tmpfs=/tmp:rw,noexec,nosuid,size=32m",
    "--tmpfs=/home/sandbox:rw,noexec,nosuid,size=16m",
)


def _run_container(code: str, *, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["docker", "run", *BASE_FLAGS, IMAGE, "python", "-c", code],
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
        env=os.environ.copy(),
    )


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def _live_checks() -> dict[str, bool]:
    non_root = _run_container("import os; print(os.getuid())")
    _require(non_root.returncode == 0 and non_root.stdout.strip() == "65532", "non-root failed")

    rootfs = _run_container("from pathlib import Path; Path('/blocked').write_text('x')")
    _require(rootfs.returncode != 0, "read-only root filesystem was writable")

    network = _run_container(
        "import socket; socket.create_connection(('1.1.1.1', 443), timeout=1)", timeout=10
    )
    _require(network.returncode != 0, "test-stage network was reachable")

    environment = _run_container(
        "import os,sys; sys.exit(1 if 'CODEREVIEW_PHASE3_CANARY' in os.environ else 0)"
    )
    _require(environment.returncode == 0, "host environment leaked into container")

    socket_check = _run_container(
        "from pathlib import Path; import sys; "
        "sys.exit(1 if Path('/var/run/docker.sock').exists() else 0)"
    )
    _require(socket_check.returncode == 0, "host Docker socket was visible")

    disk = _run_container(
        "from pathlib import Path\n"
        "try:\n"
        " p=Path('/tmp/fill'); p.write_bytes(b'x' * (40 * 1024 * 1024))\n"
        "except OSError:\n"
        " raise SystemExit(0)\n"
        "raise SystemExit(1)",
        timeout=30,
    )
    _require(disk.returncode == 0, "tmpfs disk limit was not enforced")

    with tempfile.TemporaryDirectory() as temporary:
        workspace = Path(temporary)
        execution = DockerSandbox(image=IMAGE, workspace_limit_bytes=8 * 1024 * 1024).execute(
            workspace,
            TestCommand(
                command_id="workspace-disk-fill",
                kind=CheckKind.BUILD,
                argv=(
                    "python",
                    "-c",
                    "__import__('pathlib').Path('fill').write_bytes(b'x'*(64*1024*1024))",
                ),
                timeout_seconds=30,
            ),
        )
        _require(
            execution.timed_out and "workspace disk budget exceeded" in execution.stderr,
            "workspace disk budget was not enforced",
        )

    pids = _run_container(
        "import subprocess,time\n"
        "children=[]; blocked=False\n"
        "try:\n"
        " for _ in range(256): children.append(subprocess.Popen(['sleep','2']))\n"
        "except OSError: blocked=True\n"
        "for child in children: child.terminate()\n"
        "raise SystemExit(0 if blocked else 1)",
        timeout=20,
    )
    _require(pids.returncode == 0, "PID limit did not block bounded process fan-out")

    memory = subprocess.run(
        [
            "docker",
            "run",
            *BASE_FLAGS,
            IMAGE,
            "python",
            "-c",
            "data=bytearray(700 * 1024 * 1024); print(len(data))",
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    _require(memory.returncode != 0, "memory limit did not block oversized allocation")

    name = f"codereview-phase3-timeout-{int(time.time() * 1000)}"
    try:
        subprocess.run(
            [
                "docker",
                "run",
                "--name",
                name,
                *BASE_FLAGS[1:],
                IMAGE,
                "python",
                "-c",
                "import time; time.sleep(30)",
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=2,
        )
        raise RuntimeError("wall-time command unexpectedly completed")
    except subprocess.TimeoutExpired:
        pass
    finally:
        subprocess.run(
            ["docker", "rm", "--force", name],
            check=False,
            capture_output=True,
            text=True,
        )

    return {
        "disk_fill_blocked": True,
        "host_environment_hidden": True,
        "host_socket_hidden": True,
        "memory_exhaustion_blocked": True,
        "network_exfiltration_blocked": True,
        "non_root": True,
        "pid_exhaustion_blocked": True,
        "read_only_rootfs": True,
        "wall_time_enforced": True,
        "workspace_disk_budget_blocked": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(".artifacts/phase3/sandbox-validation.json"),
    )
    args = parser.parse_args()

    profile = json.loads(Path("deploy/sandbox/phase3-profile.json").read_text(encoding="utf-8"))
    dependency = json.loads(
        Path("deploy/sandbox/dependency-prepare-profile.json").read_text(encoding="utf-8")
    )
    _require(profile["network"] == "none", "test network must be disabled")
    _require(profile["cap_drop"] == ["ALL"], "all capabilities must be dropped")
    _require(profile["read_only_root"] is True, "root filesystem must be read-only")
    _require(profile["no_host_socket"] is True, "host socket denial must be explicit")
    _require(dependency["execute_repository_code"] is False, "prepare stage cannot execute code")
    _require(dependency["source_mount"] == "ro", "prepare source mount must be read-only")
    _require(dependency["hashes_required"] is True, "dependency hashes must be required")

    build = subprocess.run(
        ["docker", "build", "-f", "deploy/sandbox/Dockerfile.phase3", "-t", IMAGE, "."],
        check=False,
        capture_output=True,
        text=True,
        timeout=600,
    )
    _require(build.returncode == 0, f"Phase 3 image build failed: {build.stderr[-2000:]}")
    image = json.loads(
        subprocess.run(
            ["docker", "image", "inspect", IMAGE],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    )[0]
    info = json.loads(
        subprocess.run(
            ["docker", "info", "--format", "{{json .}}"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    )
    security_options = tuple(str(item).lower() for item in info.get("SecurityOptions", ()))
    runtimes = tuple(sorted(str(item) for item in info.get("Runtimes", {})))
    rootless = any("rootless" in item for item in security_options)
    apparmor = any("apparmor" in item for item in security_options)
    gvisor = "runsc" in runtimes

    previous_canary = os.environ.get("CODEREVIEW_PHASE3_CANARY")
    os.environ["CODEREVIEW_PHASE3_CANARY"] = "must-not-leak"
    try:
        checks = _live_checks()
    finally:
        if previous_canary is None:
            os.environ.pop("CODEREVIEW_PHASE3_CANARY", None)
        else:
            os.environ["CODEREVIEW_PHASE3_CANARY"] = previous_canary

    record = {
        "apparmor_available": apparmor,
        "docker_security_options": security_options,
        "gvisor_available": gvisor,
        "image_digest": image["Id"],
        "local_gate_passed": all(checks.values()),
        "negative_checks": checks,
        "production_ready": rootless and gvisor and apparmor and all(checks.values()),
        "rootless_daemon": rootless,
        "runtimes": runtimes,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
