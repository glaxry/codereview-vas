import json
from pathlib import Path

from evals.models import EvalBaselineReport, EvalCase, load_suite_manifest
from evals.runner import build_report

ROOT = Path(__file__).resolve().parents[3]


def test_smoke_report_matches_checked_in_baseline() -> None:
    manifest = load_suite_manifest(ROOT / "evals" / "manifests" / "phase0-smoke.yaml")
    report = build_report(manifest)
    baseline = EvalBaselineReport.model_validate_json(
        (ROOT / manifest.baseline_report).read_text(encoding="utf-8")
    )

    assert report == baseline
    assert report.baseline_kind == "evaluation-harness-fixture-no-model"
    assert report.provenance.model_cost_microusd == 0


def test_dataset_has_required_size_and_clean_case_ratio() -> None:
    lines = (
        (ROOT / "evals" / "datasets" / "phase0-golden-v1.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    )
    cases = [EvalCase.model_validate(json.loads(line)) for line in lines if line.strip()]
    clean_count = sum(not case.ground_truth_issues for case in cases)

    assert 20 <= len(cases) <= 50
    assert clean_count / len(cases) >= 0.20


def test_phase1_report_is_paired_to_phase0_with_full_provenance() -> None:
    manifest = load_suite_manifest(ROOT / "evals" / "manifests" / "phase1-smoke.yaml")
    report = build_report(manifest)

    assert report.evaluator_version == "1.1.0"
    assert report.dataset_source_license == "Apache-2.0 synthetic fixtures"
    assert report.paired_comparison is not None
    assert report.paired_comparison.sample_count == report.metrics.sample_count
    assert report.paired_comparison.precision_delta == 0.0
