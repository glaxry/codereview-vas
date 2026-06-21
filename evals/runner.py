"""Offline fixture-only evaluation runner; no model or network calls."""

import argparse
import json
from pathlib import Path
from typing import cast

from pydantic import BaseModel

from .metrics import compute_metrics
from .models import (
    EvalBaselineReport,
    EvalCase,
    EvalSuiteManifest,
    Prediction,
    load_suite_manifest,
)
from .phase2 import build_phase2_report

ROOT = Path(__file__).resolve().parents[1]


def _load_jsonl[ModelT: BaseModel](path: Path, model: type[ModelT]) -> tuple[ModelT, ...]:
    return tuple(
        model.model_validate(cast(object, json.loads(line)))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    )


def build_report(manifest: EvalSuiteManifest) -> EvalBaselineReport:
    cases = _load_jsonl(ROOT / manifest.dataset, EvalCase)
    predictions = _load_jsonl(ROOT / manifest.predictions, Prediction)
    if not 20 <= len(cases) <= 50:
        raise ValueError("evaluation dataset must contain 20 to 50 cases")
    metrics = compute_metrics(cases, predictions)
    if metrics.no_defect_sample_count / metrics.sample_count < 0.20:
        raise ValueError("at least 20% of cases must be no-defect cases")
    return EvalBaselineReport(
        suite_id=manifest.suite_id,
        suite_version=manifest.version,
        random_seed=manifest.random_seed,
        baseline_kind="evaluation-harness-fixture-no-model",
        provenance=manifest.provenance,
        metrics=metrics,
    )


def _json_text(report: EvalBaselineReport) -> str:
    return json.dumps(report.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--suite", default="smoke", choices=("smoke", "phase1-smoke", "phase2-smoke")
    )
    parser.add_argument("--update-baseline", action="store_true")
    args = parser.parse_args()
    if args.suite == "phase2-smoke":
        phase2_manifest, phase2_report = build_phase2_report(
            ROOT, ROOT / "evals" / "manifests" / "phase2-smoke.yaml"
        )
        baseline_path = ROOT / phase2_manifest.baseline_report
        rendered = (
            json.dumps(phase2_report.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"
        )
        if args.update_baseline:
            baseline_path.parent.mkdir(parents=True, exist_ok=True)
            baseline_path.write_text(rendered, encoding="utf-8", newline="\n")
            return 0
        if not baseline_path.is_file() or baseline_path.read_text(encoding="utf-8") != rendered:
            print("Phase 2 evaluation comparison drift")
            return 1
        print(rendered, end="")
        return 0
    manifest_name = "phase0-smoke.yaml" if args.suite == "smoke" else "phase1-smoke.yaml"
    manifest = load_suite_manifest(ROOT / "evals" / "manifests" / manifest_name)
    report = build_report(manifest)
    baseline_path = ROOT / manifest.baseline_report
    rendered = _json_text(report)
    if args.update_baseline:
        baseline_path.parent.mkdir(parents=True, exist_ok=True)
        baseline_path.write_text(rendered, encoding="utf-8", newline="\n")
        return 0
    if not baseline_path.is_file() or baseline_path.read_text(encoding="utf-8") != rendered:
        print("evaluation baseline drift; run with --update-baseline after semantic review")
        return 1
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
