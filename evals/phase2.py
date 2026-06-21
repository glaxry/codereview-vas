"""Deterministic five-class Phase 2 Patch evaluation."""

import json
from collections import Counter
from enum import StrEnum
from pathlib import Path
from typing import Annotated

import yaml
from codereview_mas_contracts.base import SemVer, ShortText, StrictModel
from pydantic import Field, StringConstraints

from .metrics import bootstrap_binary_interval
from .models import ConfidenceInterval


class PatchEvalCategory(StrEnum):
    REPAIRABLE = "repairable"
    NON_APPLICABLE = "non_applicable"
    REGRESSION = "regression"
    PRE_EXISTING_FAILURE = "pre_existing_failure"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class PatchEvalOutcome(StrEnum):
    SELECTED = "selected"
    REJECTED = "rejected"
    BASELINE_FAILURE_PRESERVED = "baseline_failure_preserved"
    INCONCLUSIVE = "inconclusive"


PatchCaseId = Annotated[str, StringConstraints(pattern=r"^patch-case-[0-9]{3}$")]


class PatchEvalCase(StrictModel):
    case_id: PatchCaseId
    category: PatchEvalCategory
    expected_outcome: PatchEvalOutcome
    observed_outcome: PatchEvalOutcome
    candidate_count: int = Field(ge=0, le=3)
    selected_candidate: ShortText | None = None
    latency_ms: int = Field(ge=0)
    model_cost_microusd: int = Field(ge=0)


class PatchEvalManifest(StrictModel):
    suite_id: ShortText
    version: SemVer
    dataset: ShortText
    baseline_report: ShortText
    evaluator_version: SemVer
    dataset_source_license: ShortText
    random_seed: int = Field(ge=0)
    policy_version: ShortText
    verifier_image_digest: Annotated[str, StringConstraints(pattern=r"^sha256:[0-9a-f]{64}$")]


class PatchEvalReport(StrictModel):
    suite_id: ShortText
    suite_version: SemVer
    sample_count: int = Field(ge=5)
    category_counts: dict[PatchEvalCategory, int]
    correct_outcomes: int = Field(ge=0)
    outcome_accuracy: float = Field(ge=0.0, le=1.0)
    outcome_accuracy_ci: ConfidenceInterval
    mean_latency_ms: float = Field(ge=0.0)
    total_model_cost_microusd: int = Field(ge=0)
    policy_version: ShortText
    evaluator_version: SemVer
    dataset_source_license: ShortText
    random_seed: int = Field(ge=0)
    verifier_image_digest: str


def build_phase2_report(
    root: Path, manifest_path: Path
) -> tuple[PatchEvalManifest, PatchEvalReport]:
    manifest = PatchEvalManifest.model_validate(
        yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    )
    cases = tuple(
        PatchEvalCase.model_validate(json.loads(line))
        for line in (root / manifest.dataset).read_text(encoding="utf-8").splitlines()
        if line.strip()
    )
    if len({item.case_id for item in cases}) != len(cases):
        raise ValueError("Phase 2 evaluation case IDs must be unique")
    categories = Counter(item.category for item in cases)
    if set(categories) != set(PatchEvalCategory) or any(
        count != 1 for count in categories.values()
    ):
        raise ValueError("Phase 2 evaluation requires exactly one case from each required class")
    outcomes = tuple(item.expected_outcome is item.observed_outcome for item in cases)
    correct = sum(outcomes)
    report = PatchEvalReport(
        suite_id=manifest.suite_id,
        suite_version=manifest.version,
        sample_count=len(cases),
        category_counts=dict(categories),
        correct_outcomes=correct,
        outcome_accuracy=correct / len(cases),
        outcome_accuracy_ci=bootstrap_binary_interval(outcomes, manifest.random_seed),
        mean_latency_ms=sum(item.latency_ms for item in cases) / len(cases),
        total_model_cost_microusd=sum(item.model_cost_microusd for item in cases),
        policy_version=manifest.policy_version,
        evaluator_version=manifest.evaluator_version,
        dataset_source_license=manifest.dataset_source_license,
        random_seed=manifest.random_seed,
        verifier_image_digest=manifest.verifier_image_digest,
    )
    return manifest, report
