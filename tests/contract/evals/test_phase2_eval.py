from pathlib import Path

from evals.phase2 import PatchEvalCategory, build_phase2_report


def test_phase2_eval_has_all_five_classes_and_no_paid_model_cost() -> None:
    _, report = build_phase2_report(Path.cwd(), Path("evals/manifests/phase2-smoke.yaml"))

    assert set(report.category_counts) == set(PatchEvalCategory)
    assert report.sample_count == 5
    assert report.outcome_accuracy == 1.0
    assert report.outcome_accuracy_ci.random_seed == 20260621
    assert report.evaluator_version == "1.1.0"
    assert report.total_model_cost_microusd == 0
