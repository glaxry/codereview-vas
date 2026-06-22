"""Canonical Phase 5 readiness Gate; all historical Gates remain prerequisites."""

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
    _run("Phase 0-4 regression Gate", (python, "-m", "tools.phase4_gate"))
    _run("Phase 5 readiness asset validation", (python, "-m", "tools.check_phase5_readiness"))
    _run(
        "Phase 5 capacity evidence drift",
        (python, "-m", "tools.generate_phase5_capacity", "--check"),
    )
    _run("Phase 5 local fault drills", (python, "-m", "tools.run_phase5_drills"))
    _run("Phase 5 ACP contracts", (pytest, "tests/contract/phase5", "-q"))
    _run(
        "Phase 5 evaluation contract",
        (pytest, "tests/contract/evals/test_phase5_eval.py", "-q"),
    )
    _run(
        "Phase 5 unit readiness",
        (
            pytest,
            "tests/unit/observability",
            "tests/unit/operations",
            "tests/unit/capacity",
            "tests/unit/acp",
            "tests/unit/tools/test_phase5_readiness.py",
            "-q",
        ),
    )
    _run(
        "Phase 5 integration readiness",
        (pytest, "tests/integration/operations", "tests/integration/acp", "-q"),
    )
    _run(
        "Phase 5 security readiness",
        (pytest, "tests/security/test_phase5_readiness.py", "-q"),
    )
    _run("Phase 5 offline evaluation", (python, "-m", "evals.runner", "--suite", "phase5-smoke"))
    _run("contract drift", (python, "-m", "tools.export_schemas", "--check"))
    _run(
        "online evaluation Schema drift",
        (python, "-m", "tools.export_online_eval_schemas", "--check"),
    )
    _run("contract compatibility", (python, "-m", "tools.check_contract_compatibility"))
    _run("sensitive information", (python, "-m", "tools.check_sensitive_information"))
    print(
        "\nPhase 5 engineering readiness gate passed; "
        "production promotion still requires explicit approval.",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
