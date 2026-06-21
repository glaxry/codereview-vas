"""Canonical cross-platform Phase 1 verification gate."""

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
    _run("OpenAPI drift", (python, "-m", "tools.generate_openapi", "--check"))
    _run("generated TypeScript", (npm, "run", "types:check"))
    _run("generated OpenAPI client", (npm, "run", "openapi:check"))
    _run("generated Python OpenAPI client", (python, "-m", "tools.check_openapi_python_client"))
    _run("D05 sandbox baseline", (python, "-m", "tools.check_sandbox_baseline", "--runtime"))
    _run("documentation", (npm, "run", "docs:check"))
    _run("format", (ruff, "format", "--check", "."))
    _run("lint", (ruff, "check", "."))
    _run("types", (mypy, "."))
    _run("unit tests", (pytest, "tests/unit", "-q"))
    _run("contract tests", (pytest, "tests/contract", "-q"))
    _run("migration recovery", (python, "-m", "tools.migration_smoke"))
    _run("integration tests", (pytest, "tests/integration", "-q", "-m", "not phase2"))
    _run("end-to-end tests", (pytest, "tests/e2e", "-q"))
    _run("replay tests", (pytest, "tests/replay", "-q"))
    _run("security tests", (pytest, "tests/security", "-q"))
    _run("sensitive information", (python, "-m", "tools.check_sensitive_information"))
    _run("event compatibility", (python, "-m", "tools.check_event_compatibility"))
    _run("Prompt manifest", (python, "-m", "tools.validate_prompt_manifest"))
    _run("Phase 0 evaluation", (python, "-m", "evals.runner", "--suite", "smoke"))
    _run(
        "Phase 1 evaluation",
        (python, "-m", "evals.runner", "--suite", "phase1-smoke"),
    )
    _run("migration metadata drift", (alembic, "check"))
    _run("alembic head", (alembic, "current"))
    print("\nPhase 1 gate passed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
