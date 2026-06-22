from codereview_mas_contracts.enums import IssueCategory, Severity

from evals.online import (
    OnlineCaseObservation,
    OnlineEvalCase,
    OnlineReviewFinding,
    OnlineReviewOutput,
    score_online_cases,
)


def _case(case_id: str, *, expected_issue: bool) -> OnlineEvalCase:
    return OnlineEvalCase(
        case_id=case_id,
        task="Review a synthetic change.",
        path="src/example.py",
        base_code="def value():\n    return 1\n",
        head_code="def value():\n    return 2\n",
        changed_line_start=2,
        changed_line_end=2,
        expected_issue=expected_issue,
        expected_line=2 if expected_issue else None,
        source_license="Apache-2.0 synthetic fixture",
        sensitive_data_checked=True,
    )


def test_online_scoring_uses_grounded_location_and_clean_case_unit() -> None:
    cases = (
        _case("live-case-001", expected_issue=True),
        _case("live-case-002", expected_issue=False),
    )
    finding = OnlineReviewFinding(
        path="src/example.py",
        line=2,
        category=IssueCategory.CORRECTNESS,
        severity=Severity.MEDIUM,
        confidence=0.9,
        title="Changed result",
        claim="The introduced return value changes required behavior.",
        impact="Callers receive an incorrect value.",
    )
    observations = (
        OnlineCaseObservation(
            case_id="live-case-001",
            output=OnlineReviewOutput(findings=(finding,)),
            schema_valid=True,
            input_hash="sha256:" + "a" * 64,
            output_hash="sha256:" + "b" * 64,
            input_tokens=100,
            output_tokens=50,
            cost_microusd=10,
            latency_ms=20,
        ),
        OnlineCaseObservation(
            case_id="live-case-002",
            output=OnlineReviewOutput(),
            schema_valid=True,
            input_hash="sha256:" + "c" * 64,
            output_hash="sha256:" + "d" * 64,
            input_tokens=100,
            output_tokens=10,
            cost_microusd=5,
            latency_ms=15,
        ),
    )

    metrics, results = score_online_cases(cases, observations, random_seed=20260622)

    assert metrics.precision == 1.0
    assert metrics.defect_recall == 1.0
    assert metrics.location_accuracy == 1.0
    assert metrics.clean_false_positive_rate == 0.0
    assert metrics.total_cost_microusd == 15
    assert all(result.schema_valid for result in results)
