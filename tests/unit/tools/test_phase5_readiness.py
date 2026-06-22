from pathlib import Path

from codereview_mas_capacity import build_capacity_report, load_capacity_dataset

from tools.check_phase5_readiness import ROOT, check


def test_phase5_configs_have_runbooks_drills_and_disabled_deployments() -> None:
    results = check()
    assert "alerts=10" in results
    assert "drills=6" in results
    assert "external_side_effects=false" in results


def test_capacity_dataset_is_measured_and_explains_p50_p95() -> None:
    report = build_capacity_report(
        load_capacity_dataset(ROOT / "config" / "capacity" / "phase5-local-measurements.json")
    )
    assert report.sample_count == 13
    assert report.measured_sample_count == 10
    assert report.assumed_sample_count == 3
    assert report.p95_cost_microusd >= report.p50_cost_microusd > 0
    assert report.p95_sandbox_ms >= report.p50_sandbox_ms > 0
    assert Path("docs/engineering/14-capacity/cost-capacity.md").is_file()
