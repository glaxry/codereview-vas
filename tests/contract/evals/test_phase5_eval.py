from pathlib import Path

from evals.phase5 import Phase5EvalCategory, build_phase5_report

ROOT = Path(__file__).resolve().parents[3]


def test_phase5_readiness_evaluation_is_complete_offline_and_non_production() -> None:
    _, report = build_phase5_report(ROOT, ROOT / "evals/manifests/phase5-smoke.yaml")
    assert report.sample_count == len(Phase5EvalCategory)
    assert report.passed_count == report.sample_count
    assert report.external_side_effect_count == 0
    assert report.locally_measured_count == report.sample_count
    assert not report.production_ready
    assert len(report.manual_approvals_required) >= 5
