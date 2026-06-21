from pathlib import Path

import pytest
from codereview_mas_contracts.common import Budget
from codereview_mas_contracts.phase1 import ReviewHypothesisBatch
from codereview_mas_model_gateway import (
    ModelBudgetExceededError,
    ModelGateway,
    ModelProfile,
    PromptEntry,
    StaticFakeProvider,
    load_prompt_manifest,
)

from tools.sample_contracts import HYPOTHESIS_BATCH, PROMPT_INPUT

ROOT = Path(__file__).resolve().parents[3]


def _prompt() -> PromptEntry:
    manifest = load_prompt_manifest(ROOT / "prompts" / "manifest.yaml")
    return next(
        entry for entry in manifest.prompts if entry.prompt_id == "review.correctness.python"
    )


def _profile() -> ModelProfile:
    return ModelProfile(
        profile_id="review-fast-fixture",
        provider="fake",
        model_name="fake-structured-reviewer",
        capabilities=("structured_output",),
        max_input_tokens=32_000,
        max_output_tokens=4_000,
        cost_per_input_token_microusd=0,
        cost_per_output_token_microusd=0,
    )


def test_gateway_validates_structured_output_and_records_redacted_metadata() -> None:
    provider = StaticFakeProvider(HYPOTHESIS_BATCH)
    gateway = ModelGateway(
        profiles={"review-fast-fixture": _profile()},
        provider=provider,
        repository_root=ROOT,
    )

    result = gateway.invoke_structured(
        profile_id="review-fast-fixture",
        prompt=_prompt(),
        input_value=PROMPT_INPUT,
        output_model=ReviewHypothesisBatch,
        budget=Budget(
            max_model_tokens=40_000,
            max_tool_calls=0,
            max_cost_microusd=0,
            timeout_seconds=60,
        ),
    )

    assert result.output == HYPOTHESIS_BATCH
    assert provider.calls == 1
    metadata = result.metadata.model_dump_json()
    assert "return bool(token)" not in metadata
    assert result.metadata.input_hash.startswith("sha256:")
    assert result.metadata.invocation.prompt_version == "1.0.0"


def test_gateway_rejects_budget_before_provider_call() -> None:
    provider = StaticFakeProvider(HYPOTHESIS_BATCH)
    gateway = ModelGateway(
        profiles={"review-fast-fixture": _profile()},
        provider=provider,
        repository_root=ROOT,
    )

    with pytest.raises(ModelBudgetExceededError):
        gateway.invoke_structured(
            profile_id="review-fast-fixture",
            prompt=_prompt(),
            input_value=PROMPT_INPUT,
            output_model=ReviewHypothesisBatch,
            budget=Budget(
                max_model_tokens=1,
                max_tool_calls=0,
                max_cost_microusd=0,
                timeout_seconds=60,
            ),
        )

    assert provider.calls == 0
