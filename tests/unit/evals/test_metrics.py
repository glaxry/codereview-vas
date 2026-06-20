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
