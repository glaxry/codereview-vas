"""Typed contracts for explicit paid full-flow model acceptance."""

from datetime import date
from pathlib import Path
from typing import Annotated, cast

import yaml
from codereview_mas_contracts.base import (
    GitSha,
    NonEmptyText,
    SemVer,
    Sha256Digest,
    ShortText,
    StrictModel,
    UtcDatetime,
)
from codereview_mas_contracts.enums import CheckStatus, VerificationDecision
from pydantic import Field, StringConstraints, model_validator

RepositoryPath = Annotated[str, StringConstraints(min_length=1, max_length=4096)]
ReplacementSource = Annotated[str, StringConstraints(min_length=1, max_length=200_000)]


class OnlinePatchInput(StrictModel):
    accepted_issue_title: ShortText
    accepted_issue_claim: NonEmptyText
    accepted_issue_impact: NonEmptyText
    path: RepositoryPath
    line: int = Field(ge=1)
    base_sha: GitSha
    target_blob_hash: GitSha
    source_code: NonEmptyText
    candidate_count: int = Field(ge=2, le=3)
    max_changed_files: int = Field(ge=1, le=3)
    max_changed_lines: int = Field(ge=1, le=120)
    allow_test_changes: bool = False


class OnlinePatchProposal(StrictModel):
    replacement_source: ReplacementSource
    intent: NonEmptyText
    hypothesis: NonEmptyText
    assumptions: tuple[NonEmptyText, ...] = Field(default=(), max_length=16)
    risk_flags: tuple[ShortText, ...] = Field(default=(), max_length=16)


class OnlinePatchOutput(StrictModel):
    proposals: tuple[OnlinePatchProposal, ...] = Field(min_length=2, max_length=3)

    @model_validator(mode="after")
    def require_distinct_sources(self) -> OnlinePatchOutput:
        if len({proposal.replacement_source for proposal in self.proposals}) != len(self.proposals):
            raise ValueError("online Patch proposals must be distinct")
        return self


class FullFlowManifest(StrictModel):
    suite_id: ShortText
    version: SemVer
    evaluator_version: SemVer
    fixture_root: RepositoryPath
    dataset_source_license: ShortText
    report_directory: RepositoryPath
    provider: ShortText
    model_name: ShortText
    model_profile: ShortText
    review_prompt_id: ShortText
    review_prompt_version: SemVer
    patch_prompt_id: ShortText
    patch_prompt_version: SemVer
    candidate_count: int = Field(ge=2, le=3)
    max_output_tokens: int = Field(gt=0)
    max_model_tokens_per_call: int = Field(gt=0)
    max_cost_microusd_per_call: int = Field(gt=0)
    verifier_image: ShortText


class FullFlowInvocation(StrictModel):
    stage: Annotated[str, StringConstraints(pattern=r"^(review|patch_synthesis)$")]
    prompt_id: ShortText
    prompt_version: SemVer
    input_hash: Sha256Digest
    output_hash: Sha256Digest
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    cost_microusd: int = Field(ge=0)
    latency_ms: int = Field(ge=0)


class FullFlowCandidateResult(StrictModel):
    candidate_hash: Sha256Digest
    decision: VerificationDecision
    hard_gate_passed: bool
    fail_to_pass: bool
    pass_to_pass: bool
    diff_line_coverage: float = Field(ge=0.0, le=1.0)
    worktree_cleaned: bool


class FullFlowReport(StrictModel):
    suite_id: ShortText
    suite_version: SemVer
    evaluator_version: SemVer
    generated_at: UtcDatetime
    dataset_source_license: ShortText
    provider: ShortText
    model_name: ShortText
    model_profile: ShortText
    pricing_date: date
    external_model_calls: bool
    raw_content_retained: bool
    change_intelligence_completed: bool
    grounded_issue_count: int = Field(ge=0)
    candidate_count: int = Field(ge=0)
    baseline_regression_status: CheckStatus
    selected_candidate_hash: Sha256Digest | None = None
    verified_memory_written: bool
    invocations: tuple[FullFlowInvocation, ...] = Field(min_length=2, max_length=2)
    candidates: tuple[FullFlowCandidateResult, ...] = Field(min_length=2, max_length=3)
    total_input_tokens: int = Field(ge=0)
    total_output_tokens: int = Field(ge=0)
    total_cost_microusd: int = Field(ge=0)
    total_model_latency_ms: int = Field(ge=0)

    @model_validator(mode="after")
    def require_successful_full_flow(self) -> FullFlowReport:
        if self.candidate_count != len(self.candidates):
            raise ValueError("candidate count does not match candidate results")
        if self.verified_memory_written and self.selected_candidate_hash is None:
            raise ValueError("verified Memory requires a selected candidate")
        return self


def load_full_flow_manifest(path: Path) -> FullFlowManifest:
    return FullFlowManifest.model_validate(
        cast(object, yaml.safe_load(path.read_text(encoding="utf-8")))
    )
