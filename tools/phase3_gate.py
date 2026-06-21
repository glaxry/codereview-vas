"""Canonical Phase 3 Gate; all earlier phases remain mandatory prerequisites."""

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
    _tool("docker")
    _run("Phase 0-2 regression Gate", (python, "-m", "tools.phase2_gate"))
    _run("Phase 3 sandbox negative tests", (python, "-m", "tools.check_phase3_sandbox"))
    _run(
        "Phase 3 supply-chain evidence",
        (python, "-m", "tools.generate_phase3_supply_chain"),
    )
    _run("Phase 3 contracts", (pytest, "tests/contract/phase3", "-q"))
    _run(
        "Phase 3 evaluation contracts",
        (pytest, "tests/contract/evals/test_phase3_eval.py", "-q"),
    )
    _run(
        "Phase 3 unit verification",
        (
            pytest,
            "tests/unit/verification/test_dependency_prepare_policy.py",
            "tests/unit/verification/test_phase3_deep_checks.py",
            "tests/unit/verification/test_phase3_policy.py",
            "-q",
        ),
    )
    _run(
        "Phase 3 security regression",
        (
            pytest,
            "tests/security/test_phase3_profiles.py",
            "tests/security/test_phase3_security_primitives.py",
            "-q",
        ),
    )
    _run("Phase 3 evaluation", (python, "-m", "evals.runner", "--suite", "phase3-smoke"))
    _run("contract drift", (python, "-m", "tools.export_schemas", "--check"))
    _run("contract compatibility", (python, "-m", "tools.check_contract_compatibility"))
    print("\nPhase 3 gate passed; Phase 4 remains unauthorized.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
