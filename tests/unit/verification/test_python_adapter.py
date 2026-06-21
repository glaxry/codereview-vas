from codereview_mas_contracts import CheckKind
from codereview_mas_contracts import TestSemantic as Phase2TestSemantic
from codereview_mas_verification import PythonLanguageAdapter


def test_python_plan_is_bounded_and_covers_required_checks() -> None:
    plan = PythonLanguageAdapter().build_plan(base_sha="a" * 40)

    assert [command.kind for command in plan.commands] == [
        CheckKind.SYNTAX,
        CheckKind.STATIC_ANALYSIS,
        CheckKind.EXISTING_TESTS,
        CheckKind.COVERAGE,
    ]
    assert all(command.timeout_seconds <= 300 for command in plan.commands)
    assert plan.commands[2].semantic is Phase2TestSemantic.PASS_TO_PASS
    assert all("shell" not in command.argv for command in plan.commands)


def test_adapter_normalizes_tool_versions() -> None:
    versions = PythonLanguageAdapter().tool_versions()

    assert versions.python.startswith("3.14.")
    assert versions.pytest
    assert versions.coverage
    assert versions.ruff
