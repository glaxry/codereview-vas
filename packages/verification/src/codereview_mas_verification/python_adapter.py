"""Deterministic Python build/test/static/coverage planning."""

import platform
from importlib.metadata import version

from codereview_mas_contracts import CheckKind, TestCommand, TestPlan, TestSemantic
from codereview_mas_contracts.base import GitSha

PLAN_VERSION = "1.0.0"
POLICY_VERSION = "phase2-policy-1"


class ToolVersions:
    def __init__(self, *, python: str, pytest: str, coverage: str, ruff: str) -> None:
        self.python = python
        self.pytest = pytest
        self.coverage = coverage
        self.ruff = ruff


class PythonLanguageAdapter:
    """Produce argv-only plans; no shell parsing or repository discovery."""

    def build_plan(self, *, base_sha: GitSha) -> TestPlan:
        return TestPlan(
            plan_version=PLAN_VERSION,
            base_sha=base_sha,
            commands=(
                TestCommand(
                    command_id="syntax",
                    kind=CheckKind.SYNTAX,
                    argv=("python", "-m", "compileall", "-q", "src", "tests"),
                    timeout_seconds=60,
                ),
                TestCommand(
                    command_id="static-analysis",
                    kind=CheckKind.STATIC_ANALYSIS,
                    argv=("ruff", "check", "src", "tests", "--output-format=json"),
                    timeout_seconds=120,
                ),
                TestCommand(
                    command_id="existing-tests",
                    kind=CheckKind.EXISTING_TESTS,
                    argv=("python", "-m", "pytest", "-q", "--junitxml=.phase2/junit.xml"),
                    timeout_seconds=300,
                    semantic=TestSemantic.PASS_TO_PASS,
                ),
                TestCommand(
                    command_id="coverage",
                    kind=CheckKind.COVERAGE,
                    argv=(
                        "python",
                        "-m",
                        "coverage",
                        "run",
                        "--branch",
                        "-m",
                        "pytest",
                        "-q",
                    ),
                    timeout_seconds=300,
                    semantic=TestSemantic.PASS_TO_PASS,
                ),
            ),
            timeout_seconds=780,
            policy_version=POLICY_VERSION,
        )

    def tool_versions(self) -> ToolVersions:
        return ToolVersions(
            python=platform.python_version(),
            pytest=version("pytest"),
            coverage=version("coverage"),
            ruff=version("ruff"),
        )
