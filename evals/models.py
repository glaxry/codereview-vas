"""Strict evaluation manifest, dataset, prediction, and report contracts."""

from pathlib import Path
from typing import Annotated

import yaml
from codereview_mas_contracts.base import SemVer, ShortText, StrictModel
from pydantic import Field, StringConstraints

CaseId = Annotated[str, StringConstraints(pattern=r"^case-[0-9]{3}$")]
IssueLabelId = Annotated[str, StringConstraints(pattern=r"^(issue|fp)-[0-9]{3}$")]


class EvalIssueLabel(StrictModel):
    issue_id: IssueLabelId
    category: ShortText
    severity: ShortText
    path: ShortText
    line: int = Field(ge=1)
    introduced: bool
    evidence_types: tuple[ShortText, ...] = Field(min_length=1)


class EvalCase(StrictModel):
    case_id: CaseId
    base_commit: ShortText
    head_commit: ShortText
    change_type: ShortText
    ground_truth_issues: tuple[EvalIssueLabel, ...]
    acceptable_patch_behavior: ShortText | None = None
    fail_to_pass_tests: tuple[ShortText, ...] = ()
    pass_to_pass_tests: tuple[ShortText, ...] = ()
    no_defect_confirmed_by: ShortText | None = None
    annotator: ShortText
    reviewer: ShortText
    source_license: ShortText
    sensitive_data_checked: bool


class Prediction(StrictModel):
    case_id: CaseId
    published_issue_ids: tuple[IssueLabelId, ...] = ()


class EvalProvenance(StrictModel):
    prompt_id: ShortText
    prompt_version: SemVer
    model_name: ShortText
    model_profile: ShortText
    policy_version: ShortText
    toolchain_version: ShortText
    model_cost_microusd: int = Field(ge=0)
    model_latency_ms: int = Field(ge=0)


class EvalSuiteManifest(StrictModel):
    suite_id: ShortText
    version: SemVer
    dataset: ShortText
    expected: ShortText
    predictions: ShortText
    baseline_report: ShortText
    random_seed: int = Field(ge=0)
    evaluator_version: SemVer
    dataset_source_license: ShortText
    paired_baseline_report: ShortText | None = None
    status: ShortText
    provenance: EvalProvenance


class ConfidenceInterval(StrictModel):
    confidence_level: float = Field(ge=0.0, le=1.0)
    lower: float = Field(ge=0.0, le=1.0)
    upper: float = Field(ge=0.0, le=1.0)
    resamples: int = Field(ge=100)
    random_seed: int = Field(ge=0)
    method: Annotated[str, StringConstraints(pattern=r"^percentile_bootstrap$")]


class EvalMetrics(StrictModel):
    sample_count: int = Field(ge=1)
    no_defect_sample_count: int = Field(ge=0)
    true_positives: int = Field(ge=0)
    false_positives: int = Field(ge=0)
    false_negatives: int = Field(ge=0)
    precision: float = Field(ge=0.0, le=1.0)
    recall: float = Field(ge=0.0, le=1.0)
    false_positive_rate: float = Field(ge=0.0, le=1.0)
    clean_pr_false_positive_rate: float = Field(ge=0.0, le=1.0)
    precision_ci: ConfidenceInterval
    recall_ci: ConfidenceInterval
    clean_pr_false_positive_rate_ci: ConfidenceInterval


class PairedComparison(StrictModel):
    baseline_report: ShortText
    sample_count: int = Field(ge=1)
    precision_delta: float = Field(ge=-1.0, le=1.0)
    recall_delta: float = Field(ge=-1.0, le=1.0)
    clean_pr_false_positive_rate_delta: float = Field(ge=-1.0, le=1.0)
    model_cost_microusd_delta: int
    model_latency_ms_delta: int


class EvalBaselineReport(StrictModel):
    suite_id: ShortText
    suite_version: SemVer
    random_seed: int
    evaluator_version: SemVer
    dataset_source_license: ShortText
    baseline_kind: ShortText
    provenance: EvalProvenance
    metrics: EvalMetrics
    paired_comparison: PairedComparison | None = None


def load_suite_manifest(path: Path) -> EvalSuiteManifest:
    return EvalSuiteManifest.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
