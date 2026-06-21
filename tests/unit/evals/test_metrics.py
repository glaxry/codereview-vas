import pytest

from evals.metrics import compute_metrics
from tools.generate_eval_fixtures import build_cases, build_fixture_predictions


def test_fixture_metrics_match_hand_calculation() -> None:
    metrics = compute_metrics(build_cases(), build_fixture_predictions(build_cases()))

    assert metrics.sample_count == 20
    assert metrics.no_defect_sample_count == 5
    assert metrics.true_positives == 12
    assert metrics.false_positives == 3
    assert metrics.false_negatives == 3
    assert metrics.precision == 0.8
    assert metrics.recall == 0.8
    assert metrics.false_positive_rate == 0.2
    assert metrics.clean_pr_false_positive_rate == 0.4


def test_bootstrap_intervals_are_reproducible_for_fixed_seed() -> None:
    cases = build_cases()
    predictions = build_fixture_predictions(cases)

    first = compute_metrics(cases, predictions, random_seed=20260621)
    repeated = compute_metrics(cases, predictions, random_seed=20260621)

    assert first.precision_ci == repeated.precision_ci
    assert first.recall_ci == repeated.recall_ci
    assert first.clean_pr_false_positive_rate_ci == (repeated.clean_pr_false_positive_rate_ci)
    assert first.precision_ci.lower <= first.precision <= first.precision_ci.upper


def test_eval_rejects_duplicate_case_and_prediction_ids() -> None:
    cases = build_cases()
    predictions = build_fixture_predictions(cases)

    with pytest.raises(ValueError, match="case IDs must be unique"):
        compute_metrics((*cases, cases[0]), predictions)
    with pytest.raises(ValueError, match="prediction case IDs must be unique"):
        compute_metrics(cases, (*predictions, predictions[0]))
