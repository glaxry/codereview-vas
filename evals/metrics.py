"""Deterministic hand-checkable Phase 0 evaluation metrics."""

from .models import EvalCase, EvalMetrics, Prediction


def compute_metrics(
    cases: tuple[EvalCase, ...], predictions: tuple[Prediction, ...]
) -> EvalMetrics:
    cases_by_id = {case.case_id: case for case in cases}
    predictions_by_id = {prediction.case_id: prediction for prediction in predictions}
    if set(cases_by_id) != set(predictions_by_id):
        raise ValueError("predictions must cover every case exactly once")

    true_positives = 0
    false_positives = 0
    false_negatives = 0
    no_defect_count = 0
    no_defect_cases_with_false_positive = 0

    for case_id, case in cases_by_id.items():
        expected = {issue.issue_id for issue in case.ground_truth_issues}
        published = set(predictions_by_id[case_id].published_issue_ids)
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
    return EvalMetrics(
        sample_count=len(cases),
        no_defect_sample_count=no_defect_count,
        true_positives=true_positives,
        false_positives=false_positives,
        false_negatives=false_negatives,
        precision=precision,
        recall=recall,
        false_positive_rate=false_positive_rate,
        clean_pr_false_positive_rate=clean_rate,
    )
