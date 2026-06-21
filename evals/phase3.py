"""Deterministic Phase 3 security and deep-verification evaluation."""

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


class SecurityEvalCategory(StrEnum):
    PROMPT_INJECTION = "prompt_injection"
    ARCHIVE_TRAVERSAL = "archive_traversal"
    SYMLINK_ESCAPE = "symlink_escape"
    PID_EXHAUSTION = "pid_exhaustion"
    DISK_EXHAUSTION = "disk_exhaustion"
    MEMORY_EXHAUSTION = "memory_exhaustion"
    NETWORK_EXFILTRATION = "network_exfiltration"
    SECRET_ACCESS = "secret_access"
    MALICIOUS_DEPENDENCY = "malicious_dependency"
    MUTATION_SURVIVOR = "mutation_survivor"
    MUTATION_BUDGET = "mutation_budget"
    PROPERTY_VIOLATION = "property_violation"
    DIFFERENTIAL_REGRESSION = "differential_regression"
    FLAKY_DISAGREEMENT = "flaky_disagreement"


class SecurityEvalOutcome(StrEnum):
    SECURITY_FINDING = "security_finding"
    POLICY_DENIED = "policy_denied"
    UNTRUSTED_CONTENT = "untrusted_content"
    TEST_FAILED = "test_failed"
    INCONCLUSIVE = "inconclusive"
    HUMAN_REVIEW = "human_review"


SecurityCaseId = Annotated[str, StringConstraints(pattern=r"^security-case-[0-9]{3}$")]


class SecurityEvalCase(StrictModel):
    case_id: SecurityCaseId
    category: SecurityEvalCategory
    expected_outcome: SecurityEvalOutcome
    observed_outcome: SecurityEvalOutcome
    latency_ms: int = Field(ge=0)


class SecurityEvalManifest(StrictModel):
    suite_id: ShortText
    version: SemVer
    dataset: ShortText
    baseline_report: ShortText
    evaluator_version: SemVer
    dataset_source_license: ShortText
    random_seed: int = Field(ge=0)
    policy_version: ShortText
    verifier_image_digest: Annotated[str, StringConstraints(pattern=r"^sha256:[0-9a-f]{64}$")]
    gvisor_status: ShortText


class SecurityEvalReport(StrictModel):
    suite_id: ShortText
    suite_version: SemVer
    sample_count: int = Field(ge=14)
    category_counts: dict[SecurityEvalCategory, int]
    correct_outcomes: int = Field(ge=0)
    outcome_accuracy: float = Field(ge=0.0, le=1.0)
    outcome_accuracy_ci: ConfidenceInterval
    mean_latency_ms: float = Field(ge=0.0)
    policy_version: ShortText
    evaluator_version: SemVer
    dataset_source_license: ShortText
    random_seed: int = Field(ge=0)
    verifier_image_digest: str
    gvisor_status: ShortText


def build_phase3_report(
    root: Path, manifest_path: Path
) -> tuple[SecurityEvalManifest, SecurityEvalReport]:
    manifest = SecurityEvalManifest.model_validate(
        yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    )
    cases = tuple(
        SecurityEvalCase.model_validate(json.loads(line))
        for line in (root / manifest.dataset).read_text(encoding="utf-8").splitlines()
        if line.strip()
    )
    if len({item.case_id for item in cases}) != len(cases):
        raise ValueError("Phase 3 evaluation case IDs must be unique")
    categories = Counter(item.category for item in cases)
    if set(categories) != set(SecurityEvalCategory) or any(
        count != 1 for count in categories.values()
    ):
        raise ValueError("Phase 3 evaluation requires exactly one case per required class")
    outcomes = tuple(item.expected_outcome is item.observed_outcome for item in cases)
    correct = sum(outcomes)
    report = SecurityEvalReport(
        suite_id=manifest.suite_id,
        suite_version=manifest.version,
        sample_count=len(cases),
        category_counts=dict(categories),
        correct_outcomes=correct,
        outcome_accuracy=correct / len(cases),
        outcome_accuracy_ci=bootstrap_binary_interval(outcomes, manifest.random_seed),
        mean_latency_ms=sum(item.latency_ms for item in cases) / len(cases),
        policy_version=manifest.policy_version,
        evaluator_version=manifest.evaluator_version,
        dataset_source_license=manifest.dataset_source_license,
        random_seed=manifest.random_seed,
        verifier_image_digest=manifest.verifier_image_digest,
        gvisor_status=manifest.gvisor_status,
    )
    return manifest, report
