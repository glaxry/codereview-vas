"""Canonical Phase 4 Gate; Phase 0-3 regressions remain prerequisites."""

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
    alembic = _tool("alembic")
    _run("Phase 0-3 regression Gate", (python, "-m", "tools.phase3_gate"))
    _run("Phase 4 contracts", (pytest, "tests/contract/phase4", "-q"))
    _run(
        "Phase 4 evaluation contract",
        (pytest, "tests/contract/evals/test_phase4_eval.py", "-q"),
    )
    _run(
        "Phase 4 memory/index units",
        (
            pytest,
            "tests/unit/memory",
            "tests/unit/code_intelligence/test_incremental_index.py",
            "-q",
        ),
    )
    _run(
        "Phase 4 database and RLS",
        (pytest, "tests/integration/database/test_phase4_memory.py", "-q"),
    )
    _run(
        "Phase 4 security boundaries",
        (pytest, "tests/security/test_phase4_boundaries.py", "-q"),
    )
    _run("Phase 4 migration metadata drift", (alembic, "check"))
    _run("Phase 4 evaluation", (python, "-m", "evals.runner", "--suite", "phase4-smoke"))
    _run("contract drift", (python, "-m", "tools.export_schemas", "--check"))
    _run("contract compatibility", (python, "-m", "tools.check_contract_compatibility"))
    print("\nPhase 4 gate passed; Phase 5 remains unauthorized.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
