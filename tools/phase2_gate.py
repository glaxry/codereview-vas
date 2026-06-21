"""Canonical Phase 2 Gate; Phase 1 regression is always the first prerequisite."""

import shutil
import subprocess
import sys
from collections.abc import Sequence


def _run(label: str, command: Sequence[str]) -> None:
    print(f"\n== {label} ==", flush=True)
    subprocess.run(command, check=True)


def _tool(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise RuntimeError(f"required tool is not on PATH: {name}")
    return path


def main() -> int:
    python = sys.executable
    pytest = _tool("pytest")
    npm = _tool("npm")
    _run("Phase 1 regression Gate", (python, "-m", "tools.phase1_gate"))
    _run("Phase 2 verifier image", (python, "-m", "tools.check_phase2_sandbox"))
    _run("Phase 2 contracts", (pytest, "tests/contract/phase2", "-q"))
    _run("Phase 2 evaluation contracts", (pytest, "tests/contract/evals/test_phase2_eval.py", "-q"))
    _run("Phase 2 unit verification", (pytest, "tests/unit/verification", "-q"))
    _run(
        "Phase 2 unit workflow",
        (
            pytest,
            "tests/unit/workflow/test_patch_synthesis.py",
            "tests/unit/workflow/test_patch_policy.py",
            "-q",
        ),
    )
    _run(
        "Phase 2 integration",
        (
            pytest,
            "tests/integration/verification",
            "tests/integration/workers/test_phase2_workers.py",
            "-q",
        ),
    )
    _run("Phase 2 security", (pytest, "tests/security/test_phase2_sandbox.py", "-q"))
    _run("replay regression", (pytest, "tests/replay", "-q"))
    _run("Phase 2 evaluation", (python, "-m", "evals.runner", "--suite", "phase2-smoke"))
    _run("contract drift", (python, "-m", "tools.export_schemas", "--check"))
    _run("contract compatibility", (python, "-m", "tools.check_contract_compatibility"))
    _run("OpenAPI drift", (python, "-m", "tools.generate_openapi", "--check"))
    _run("TypeScript client drift", (npm, "run", "types:check"))
    _run("OpenAPI TypeScript drift", (npm, "run", "openapi:check"))
    _run("OpenAPI Python drift", (python, "-m", "tools.check_openapi_python_client"))
    print("\nPhase 2 gate passed; Phase 3 remains unauthorized.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
