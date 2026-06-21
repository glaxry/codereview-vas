"""Deterministic, hand-checkable evaluation metrics with reproducible intervals."""

import random
from collections.abc import Callable

from .models import ConfidenceInterval, EvalCase, EvalMetrics, Prediction


def compute_metrics(
    cases: tuple[EvalCase, ...],
    predictions: tuple[Prediction, ...],
    *,
    random_seed: int = 0,
) -> EvalMetrics:
    if len({case.case_id for case in cases}) != len(cases):
        raise ValueError("evaluation case IDs must be unique")
    if len({prediction.case_id for prediction in predictions}) != len(predictions):
        raise ValueError("prediction case IDs must be unique")
    cases_by_id = {case.case_id: case for case in cases}
    predictions_by_id = {prediction.case_id: prediction for prediction in predictions}
    if set(cases_by_id) != set(predictions_by_id):
        raise ValueError("predictions must cover every case exactly once")

    ordered = tuple((case, predictions_by_id[case.case_id]) for case in cases)
    values = _metric_values(ordered)
    return EvalMetrics(
        sample_count=len(cases),
        no_defect_sample_count=values[0],
        true_positives=values[1],
        false_positives=values[2],
        false_negatives=values[3],
        precision=values[4],
        recall=values[5],
        false_positive_rate=values[6],
        clean_pr_false_positive_rate=values[7],
        precision_ci=_bootstrap_interval(ordered, lambda item: item[4], random_seed),
        recall_ci=_bootstrap_interval(ordered, lambda item: item[5], random_seed + 1),
        clean_pr_false_positive_rate_ci=_bootstrap_interval(
            ordered, lambda item: item[7], random_seed + 2
        ),
    )


def _metric_values(
    pairs: tuple[tuple[EvalCase, Prediction], ...],
) -> tuple[int, int, int, int, float, float, float, float]:
    true_positives = 0
    false_positives = 0
    false_negatives = 0
    no_defect_count = 0
    no_defect_cases_with_false_positive = 0

    for case, prediction in pairs:
        expected = {issue.issue_id for issue in case.ground_truth_issues}
        published = set(prediction.published_issue_ids)
        true_positives += len(expected & published)
        false_positives += len(published - expected)
        false_negatives += len(expected - published)
        if not expected:
            no_defect_count += 1
            if published:
                no_defect_cases_with_false_positive += 1

    published_count = true_positives + false_positives
    ground_truth_count = true_positives + false_negatives
    precision = true_positives / published_count if published_count else 1.0
    recall = true_positives / ground_truth_count if ground_truth_count else 1.0
    false_positive_rate = false_positives / published_count if published_count else 0.0
    clean_rate = no_defect_cases_with_false_positive / no_defect_count if no_defect_count else 0.0
    return (
        no_defect_count,
        true_positives,
        false_positives,
        false_negatives,
        precision,
        recall,
        false_positive_rate,
        clean_rate,
    )


def _bootstrap_interval(
    pairs: tuple[tuple[EvalCase, Prediction], ...],
    select_metric: Callable[[tuple[int, int, int, int, float, float, float, float]], float],
    random_seed: int,
    *,
    resamples: int = 1_000,
) -> ConfidenceInterval:
    generator = random.Random(random_seed)
    count = len(pairs)
    estimates = sorted(
        select_metric(
            _metric_values(tuple(pairs[generator.randrange(count)] for _ in range(count)))
        )
        for _ in range(resamples)
    )
    return ConfidenceInterval(
        confidence_level=0.95,
        lower=estimates[int(resamples * 0.025)],
        upper=estimates[int(resamples * 0.975) - 1],
        resamples=resamples,
        random_seed=random_seed,
        method="percentile_bootstrap",
    )


def bootstrap_binary_interval(
    outcomes: tuple[bool, ...], random_seed: int, *, resamples: int = 1_000
) -> ConfidenceInterval:
    if not outcomes:
        raise ValueError("binary interval requires at least one outcome")
    generator = random.Random(random_seed)
    count = len(outcomes)
    estimates = sorted(
        sum(outcomes[generator.randrange(count)] for _ in range(count)) / count
        for _ in range(resamples)
    )
    return ConfidenceInterval(
        confidence_level=0.95,
        lower=estimates[int(resamples * 0.025)],
        upper=estimates[int(resamples * 0.975) - 1],
        resamples=resamples,
        random_seed=random_seed,
        method="percentile_bootstrap",
    )
