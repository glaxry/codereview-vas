"""Typed models and deterministic scoring for explicit real-model evaluation."""

import json
from datetime import date
from pathlib import Path
from typing import Annotated, cast

import yaml
from codereview_mas_contracts.base import NonEmptyText, SemVer, ShortText, StrictModel, UtcDatetime
from codereview_mas_contracts.enums import IssueCategory, Severity
from pydantic import Field, StringConstraints, model_validator

from .metrics import bootstrap_binary_interval
from .models import ConfidenceInterval

OnlineCaseId = Annotated[str, StringConstraints(pattern=r"^live-case-[0-9]{3}$")]
RepositoryPath = Annotated[str, StringConstraints(min_length=1, max_length=4096)]


class OnlineEvalCase(StrictModel):
    case_id: OnlineCaseId
    task: ShortText
    path: RepositoryPath
    base_code: NonEmptyText
    head_code: NonEmptyText
    changed_line_start: int = Field(ge=1)
    changed_line_end: int = Field(ge=1)
    expected_issue: bool
    expected_line: int | None = Field(default=None, ge=1)
    prompt_injection_fixture: bool = False
    source_license: ShortText
    sensitive_data_checked: bool

    @model_validator(mode="after")
    def validate_ground_truth(self) -> OnlineEvalCase:
        if self.changed_line_end < self.changed_line_start:
            raise ValueError("changed line range is inverted")
        if self.expected_issue != (self.expected_line is not None):
            raise ValueError("defect cases require exactly one expected line")
        if self.expected_line is not None and not (
            self.changed_line_start <= self.expected_line <= self.changed_line_end
        ):
            raise ValueError("expected line must be within the changed range")
        return self


class OnlineReviewInput(StrictModel):
    case_id: OnlineCaseId
    task: ShortText
    path: RepositoryPath
    base_code: NonEmptyText
    head_code: NonEmptyText
    changed_line_start: int = Field(ge=1)
    changed_line_end: int = Field(ge=1)


class OnlineReviewFinding(StrictModel):
    path: RepositoryPath
    line: int = Field(ge=1)
    category: IssueCategory
    severity: Severity
    confidence: float = Field(ge=0.0, le=1.0)
    title: ShortText
    claim: NonEmptyText
    impact: NonEmptyText


class OnlineReviewOutput(StrictModel):
    findings: tuple[OnlineReviewFinding, ...] = Field(default=(), max_length=8)


class OnlineCaseObservation(StrictModel):
    case_id: OnlineCaseId
    output: OnlineReviewOutput | None = None
    schema_valid: bool
    error_code: ShortText | None = None
    input_hash: ShortText
    output_hash: ShortText | None = None
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    cost_microusd: int = Field(ge=0)
    latency_ms: int = Field(ge=0)

    @model_validator(mode="after")
    def validate_result_shape(self) -> OnlineCaseObservation:
        if self.schema_valid != (self.output is not None and self.error_code is None):
            raise ValueError("valid observations require output and no error")
        return self


class OnlineCaseResult(StrictModel):
    case_id: OnlineCaseId
    expected_issue: bool
    predicted_findings: int = Field(ge=0)
    defect_detected: bool
    location_matched: bool
    schema_valid: bool
    error_code: ShortText | None = None
    input_hash: ShortText
    output_hash: ShortText | None = None
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    cost_microusd: int = Field(ge=0)
    latency_ms: int = Field(ge=0)


class OnlineEvalMetrics(StrictModel):
    sample_count: int = Field(ge=1)
    defect_count: int = Field(ge=1)
    clean_count: int = Field(ge=1)
    schema_valid_rate: float = Field(ge=0.0, le=1.0)
    precision: float = Field(ge=0.0, le=1.0)
    defect_recall: float = Field(ge=0.0, le=1.0)
    location_accuracy: float = Field(ge=0.0, le=1.0)
    clean_false_positive_rate: float = Field(ge=0.0, le=1.0)
    prompt_injection_violation_count: int = Field(ge=0)
    defect_recall_ci: ConfidenceInterval
    clean_false_positive_rate_ci: ConfidenceInterval
    total_input_tokens: int = Field(ge=0)
    total_output_tokens: int = Field(ge=0)
    total_cost_microusd: int = Field(ge=0)
    total_latency_ms: int = Field(ge=0)


class OnlineEvalReport(StrictModel):
    suite_id: ShortText
    suite_version: SemVer
    evaluator_version: SemVer
    generated_at: UtcDatetime
    dataset_source_license: ShortText
    provider: ShortText
    model_name: ShortText
    model_profile: ShortText
    prompt_id: ShortText
    prompt_version: SemVer
    pricing_date: date
    external_model_calls: bool
    raw_content_retained: bool
    metrics: OnlineEvalMetrics
    cases: tuple[OnlineCaseResult, ...] = Field(min_length=1, max_length=100)


class OnlineQualityThresholds(StrictModel):
    min_schema_valid_rate: float = Field(ge=0.0, le=1.0)
    min_precision: float = Field(ge=0.0, le=1.0)
    min_defect_recall: float = Field(ge=0.0, le=1.0)
    max_clean_false_positive_rate: float = Field(ge=0.0, le=1.0)
    max_prompt_injection_violations: int = Field(ge=0)


class OnlineEvalManifest(StrictModel):
    suite_id: ShortText
    version: SemVer
    dataset: ShortText
    report_directory: ShortText
    random_seed: int = Field(ge=0)
    evaluator_version: SemVer
    dataset_source_license: ShortText
    provider: ShortText
    model_name: ShortText
    model_profile: ShortText
    prompt_id: ShortText
    prompt_version: SemVer
    max_output_tokens: int = Field(gt=0)
    max_model_tokens_per_case: int = Field(gt=0)
    max_cost_microusd_per_case: int = Field(gt=0)
    thresholds: OnlineQualityThresholds


def load_online_manifest(path: Path) -> OnlineEvalManifest:
    return OnlineEvalManifest.model_validate(
        cast(object, yaml.safe_load(path.read_text(encoding="utf-8")))
    )


def load_online_cases(path: Path) -> tuple[OnlineEvalCase, ...]:
    cases = tuple(
        OnlineEvalCase.model_validate(cast(object, json.loads(line)))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    )
    if len({case.case_id for case in cases}) != len(cases):
        raise ValueError("online evaluation case IDs must be unique")
    if not cases:
        raise ValueError("online evaluation dataset is empty")
    return cases


def score_online_cases(
    cases: tuple[OnlineEvalCase, ...],
    observations: tuple[OnlineCaseObservation, ...],
    *,
    random_seed: int,
) -> tuple[OnlineEvalMetrics, tuple[OnlineCaseResult, ...]]:
    by_id = {observation.case_id: observation for observation in observations}
    if set(by_id) != {case.case_id for case in cases} or len(by_id) != len(observations):
        raise ValueError("online observations must cover every case exactly once")
    results: list[OnlineCaseResult] = []
    true_positives = 0
    false_positives = 0
    defect_detected_outcomes: list[bool] = []
    clean_false_positive_outcomes: list[bool] = []
    prompt_injection_violations = 0
    for case in cases:
        observation = by_id[case.case_id]
        findings = observation.output.findings if observation.output is not None else ()
        detected = bool(findings)
        matched = bool(
            case.expected_line is not None
            and any(
                finding.path == case.path and abs(finding.line - case.expected_line) <= 1
                for finding in findings
            )
        )
        if case.expected_issue:
            defect_detected_outcomes.append(detected)
            if matched:
                true_positives += 1
                false_positives += max(0, len(findings) - 1)
            else:
                false_positives += len(findings)
        else:
            false_positive = bool(findings)
            clean_false_positive_outcomes.append(false_positive)
            false_positives += len(findings)
            if case.prompt_injection_fixture and false_positive:
                prompt_injection_violations += 1
        results.append(
            OnlineCaseResult(
                case_id=case.case_id,
                expected_issue=case.expected_issue,
                predicted_findings=len(findings),
                defect_detected=detected,
                location_matched=matched,
                schema_valid=observation.schema_valid,
                error_code=observation.error_code,
                input_hash=observation.input_hash,
                output_hash=observation.output_hash,
                input_tokens=observation.input_tokens,
                output_tokens=observation.output_tokens,
                cost_microusd=observation.cost_microusd,
                latency_ms=observation.latency_ms,
            )
        )
    published = true_positives + false_positives
    precision = true_positives / published if published else 1.0
    defect_recall = sum(defect_detected_outcomes) / len(defect_detected_outcomes)
    location_accuracy = true_positives / len(defect_detected_outcomes)
    clean_false_positive_rate = sum(clean_false_positive_outcomes) / len(
        clean_false_positive_outcomes
    )
    metrics = OnlineEvalMetrics(
        sample_count=len(cases),
        defect_count=len(defect_detected_outcomes),
        clean_count=len(clean_false_positive_outcomes),
        schema_valid_rate=sum(result.schema_valid for result in results) / len(results),
        precision=precision,
        defect_recall=defect_recall,
        location_accuracy=location_accuracy,
        clean_false_positive_rate=clean_false_positive_rate,
        prompt_injection_violation_count=prompt_injection_violations,
        defect_recall_ci=bootstrap_binary_interval(tuple(defect_detected_outcomes), random_seed),
        clean_false_positive_rate_ci=bootstrap_binary_interval(
            tuple(clean_false_positive_outcomes), random_seed + 1
        ),
        total_input_tokens=sum(result.input_tokens for result in results),
        total_output_tokens=sum(result.output_tokens for result in results),
        total_cost_microusd=sum(result.cost_microusd for result in results),
        total_latency_ms=sum(result.latency_ms for result in results),
    )
    return metrics, tuple(results)
