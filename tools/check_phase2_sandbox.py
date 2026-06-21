"""Build and exercise the pinned Phase 2 verifier image."""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "codereview-mas-verifier:phase2"


def _run(*arguments: str) -> str:
    result = subprocess.run(
        arguments,
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def main() -> int:
    _run("docker", "build", "-f", "deploy/sandbox/Dockerfile.phase2", "-t", IMAGE, ".")
    image_id = _run("docker", "image", "inspect", IMAGE, "--format", "{{.Id}}")
    command = (
        "import json,os,socket; "
        "network=False; "
        "s=socket.socket(); s.settimeout(1); "
        "\ntry:\n s.connect(('1.1.1.1',53)); network=True\nexcept OSError:\n pass\n"
        "print(json.dumps({'uid':os.getuid(),'network':network,'env':sorted(os.environ)}))"
    )
    output = _run(
        "docker",
        "run",
        "--rm",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=65532:65532",
        "--memory=512m",
        "--cpus=1",
        "--pids-limit=128",
        "--tmpfs=/tmp:rw,noexec,nosuid,size=32m",
        "--tmpfs=/home/sandbox:rw,noexec,nosuid,size=16m",
        IMAGE,
        "python",
        "-c",
        command,
    )
    evidence = json.loads(output)
    if evidence["uid"] != 65532 or evidence["network"]:
        raise RuntimeError("Phase 2 sandbox identity or network denial failed")
    versions = {
        tool: _run("docker", "run", "--rm", "--network=none", IMAGE, tool, "--version")
        for tool in ("pytest", "coverage", "ruff")
    }
    destination = ROOT / ".artifacts" / "phase2" / "sandbox-evidence.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(
            {"image": IMAGE, "image_digest": image_id, "runtime": evidence, "tools": versions},
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Phase 2 sandbox passed: {image_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
