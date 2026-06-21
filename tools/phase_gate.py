"""Canonical cross-platform Phase 0 verification gate."""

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
    npm = _tool("npm")
    ruff = _tool("ruff")
    mypy = _tool("mypy")
    pytest = _tool("pytest")
    alembic = _tool("alembic")

    _run("contract artifact drift", (python, "-m", "tools.export_schemas", "--check"))
    _run("contract compatibility", (python, "-m", "tools.check_contract_compatibility"))
    _run("evaluation fixture drift", (python, "-m", "tools.generate_eval_fixtures", "--check"))
    _run("generated TypeScript", (npm, "run", "types:check"))
    _run("documentation", (npm, "run", "docs:check"))
    _run("format", (ruff, "format", "--check", "."))
    _run("lint", (ruff, "check", "."))
    _run("types", (mypy, "."))
    _run("unit tests", (pytest, "tests/unit", "-q"))
    _run("contract tests", (pytest, "tests/contract", "-q"))
    _run("migration recovery", (python, "-m", "tools.migration_smoke"))
    _run("integration tests", (pytest, "tests/integration", "-q"))
    _run("index access plans", (python, "-m", "tools.explain_phase0_queries"))
    _run("sensitive information", (python, "-m", "tools.check_sensitive_information"))
    _run("security tests", (pytest, "tests/security", "-q"))
    _run("event compatibility", (python, "-m", "tools.check_event_compatibility"))
    _run("prompt manifest", (python, "-m", "tools.validate_prompt_manifest"))
    _run("evaluation smoke", (python, "-m", "evals.runner", "--suite", "smoke"))
    _run("migration metadata drift", (alembic, "check"))
    _run("alembic head", (alembic, "current"))
    print("\nPhase 0 gate passed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
