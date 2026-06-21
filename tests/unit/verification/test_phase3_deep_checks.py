from codereview_mas_contracts.enums import CheckStatus
from codereview_mas_verification.deep_checks import (
    FlakyClassification,
    MutationBudget,
    PropertyCase,
    classify_flaky,
    generate_touched_line_mutants,
    is_supported_pure_function,
    run_differential_cases,
    run_property_cases,
    run_touched_line_mutation,
)


def test_mutation_is_limited_to_touched_lines() -> None:
    source = "def positive(value):\n    return value > 0\n"

    untouched = generate_touched_line_mutants(source, frozenset({1}), max_mutants=10)
    touched = generate_touched_line_mutants(source, frozenset({2}), max_mutants=10)

    assert untouched == ()
    assert len(touched) == 2
    assert all(mutant != source for mutant in touched)


def test_mutation_budget_exhaustion_is_explicit() -> None:
    source = "def calculate(value):\n    return value + 1 if value > 0 else 0\n"

    result = run_touched_line_mutation(
        source,
        frozenset({2}),
        survives=lambda _mutant: False,
        budget=MutationBudget(max_mutants=1, wall_time_ms=30_000),
    )

    assert result.generated == 1
    assert result.killed == 1
    assert result.budget_exhausted is True


def test_property_runner_reports_reproducible_case_ids() -> None:
    cases = (
        PropertyCase(case_id="zero", inputs=(0,)),
        PropertyCase(case_id="negative", inputs=(-1,)),
    )

    def non_negative(values: tuple[int | float | str | bool | None, ...]) -> bool:
        value = values[0]
        assert isinstance(value, (int, float))
        return value >= 0

    result = run_property_cases(cases, non_negative)

    assert result.executed == 2
    assert result.failed_case_ids == ("negative",)
    assert result.passed is False


def test_property_eligibility_rejects_side_effects() -> None:
    pure = "def total(values):\n    return sum(values)\n"
    impure = "def save(path):\n    return path.write_text('side effect')\n"

    assert is_supported_pure_function(pure, "total") is True
    assert is_supported_pure_function(impure, "save") is False


def test_differential_runner_distinguishes_allowed_differences() -> None:
    cases = (
        PropertyCase(case_id="same", inputs=(1,)),
        PropertyCase(case_id="specified-change", inputs=(-2,)),
        PropertyCase(case_id="regression", inputs=(-1,)),
    )

    def identity(values: tuple[int | float | str | bool | None, ...]) -> int | float:
        value = values[0]
        assert isinstance(value, (int, float))
        return value

    def absolute(values: tuple[int | float | str | bool | None, ...]) -> int | float:
        return abs(identity(values))

    result = run_differential_cases(
        cases,
        old=identity,
        new=absolute,
        allowed_difference_ids=frozenset({"specified-change"}),
    )

    assert result.allowed_difference_ids == ("specified-change",)
    assert result.unexpected_difference_ids == ("regression",)
    assert result.passed is False


def test_flaky_disagreement_requires_human_review_classification() -> None:
    statuses = iter((CheckStatus.PASSED, CheckStatus.FAILED))

    result = classify_flaky(CheckStatus.FAILED, lambda: next(statuses))

    assert result.classification is FlakyClassification.SUSPECTED_FLAKY
    assert result.attempts == (
        CheckStatus.FAILED,
        CheckStatus.PASSED,
        CheckStatus.FAILED,
    )


def test_flaky_budget_exhaustion_is_inconclusive() -> None:
    result = classify_flaky(
        CheckStatus.FAILED,
        lambda: CheckStatus.FAILED,
        budget_exhausted=lambda: True,
    )

    assert result.classification is FlakyClassification.INCONCLUSIVE
    assert result.attempts == (CheckStatus.FAILED,)
