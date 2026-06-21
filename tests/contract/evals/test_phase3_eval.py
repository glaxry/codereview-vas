from pathlib import Path

from evals.phase3 import SecurityEvalCategory, build_phase3_report


def test_phase3_eval_has_one_case_per_required_category() -> None:
    root = Path.cwd()
    manifest, report = build_phase3_report(root, root / "evals" / "manifests" / "phase3-smoke.yaml")

    assert report.sample_count == len(SecurityEvalCategory)
    assert report.outcome_accuracy == 1.0
    assert report.outcome_accuracy_ci.random_seed == 20260621
    assert report.evaluator_version == "1.1.0"
    assert report.verifier_image_digest == manifest.verifier_image_digest
    assert report.gvisor_status == "not_available_on_docker_desktop"
