"""Deterministic Phase 5 production-readiness evidence evaluation."""

import json
from enum import StrEnum
from pathlib import Path
from typing import Annotated

import yaml
from codereview_mas_contracts.base import SemVer, ShortText, StrictModel
from pydantic import Field, StringConstraints


class Phase5EvalCategory(StrEnum):
    TRACE_REDACTION = "trace_redaction"
    ALERT_DRILL = "alert_drill"
    BACKUP_RECOVERY = "backup_recovery"
    COST_CAPACITY = "cost_capacity"
    DLQ_AUDIT = "dlq_audit"
    ACP_RECONNECT = "acp_reconnect"


Phase5CaseId = Annotated[str, StringConstraints(pattern=r"^phase5-case-[0-9]{3}$")]


class Phase5EvalCase(StrictModel):
    case_id: Phase5CaseId
    category: Phase5EvalCategory
    evidence_path: ShortText
    passed: bool
    external_side_effects: bool
    measured_locally: bool


class Phase5EvalManifest(StrictModel):
    suite_id: ShortText
    version: SemVer
    dataset: ShortText
    baseline_report: ShortText
    evaluator_version: SemVer
    dataset_source_license: ShortText
    random_seed: int = Field(ge=0)


class Phase5EvalReport(StrictModel):
    suite_id: ShortText
    suite_version: SemVer
    evaluator_version: SemVer
    dataset_source_license: ShortText
    random_seed: int
    sample_count: int = Field(ge=6)
    passed_count: int = Field(ge=0)
    external_side_effect_count: int = Field(ge=0)
    locally_measured_count: int = Field(ge=0)
    production_ready: bool
    manual_approvals_required: tuple[ShortText, ...] = Field(min_length=5)


def build_phase5_report(
    root: Path, manifest_path: Path
) -> tuple[Phase5EvalManifest, Phase5EvalReport]:
    manifest = Phase5EvalManifest.model_validate(
        yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    )
    cases = tuple(
        Phase5EvalCase.model_validate(json.loads(line))
        for line in (root / manifest.dataset).read_text(encoding="utf-8").splitlines()
        if line.strip()
    )
    if len({case.case_id for case in cases}) != len(cases):
        raise ValueError("Phase 5 evaluation case IDs must be unique")
    if {case.category for case in cases} != set(Phase5EvalCategory):
        raise ValueError("Phase 5 evaluation requires every readiness category")
    for case in cases:
        if not (root / case.evidence_path).is_file():
            raise ValueError(f"Phase 5 evidence is missing: {case.evidence_path}")
    report = Phase5EvalReport(
        suite_id=manifest.suite_id,
        suite_version=manifest.version,
        evaluator_version=manifest.evaluator_version,
        dataset_source_license=manifest.dataset_source_license,
        random_seed=manifest.random_seed,
        sample_count=len(cases),
        passed_count=sum(case.passed for case in cases),
        external_side_effect_count=sum(case.external_side_effects for case in cases),
        locally_measured_count=sum(case.measured_locally for case in cases),
        production_ready=False,
        manual_approvals_required=(
            "production deployment and traffic promotion",
            "cloud resources and KMS secret references",
            "external alert and notification delivery",
            "image publication and managed CI signing identity",
            "production-scale backup recovery and load test",
            "rootless daemon AppArmor and gVisor runtime acceptance",
        ),
    )
    if report.passed_count != report.sample_count or report.external_side_effect_count != 0:
        raise ValueError("Phase 5 local readiness evidence failed")
    return manifest, report
