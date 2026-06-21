from pathlib import Path

from evals.phase4 import Phase4EvalCategory, build_phase4_report


def test_phase4_eval_has_zero_stale_or_silent_conflict_injection() -> None:
    root = Path.cwd()
    manifest, report = build_phase4_report(root, root / "evals" / "manifests" / "phase4-smoke.yaml")
    assert report.sample_count == len(Phase4EvalCategory)
    assert report.memory_hit_rate == 1.0
    assert report.stale_injection_rate == 0.0
    assert report.conflict_detection_rate == 1.0
    assert report.conflict_silent_selection_count == 0
    assert report.incremental_rebuild_ratio < report.old_index_rebuild_ratio
    assert report.symbol_recall_at_k == 1.0
    assert report.index_time_ms < report.old_index_time_ms
    assert report.parser_version == manifest.parser_version
