from pathlib import Path

from codereview_mas_contracts.common import Budget
from codereview_mas_contracts.phase1 import ReviewHypothesisBatch
from codereview_mas_model_gateway import (
    ModelGateway,
    ModelProfile,
    StaticFakeProvider,
    load_prompt_manifest,
)

from tools.sample_contracts import HYPOTHESIS_BATCH, PROMPT_INPUT

ROOT = Path(__file__).resolve().parents[2]


def test_model_metadata_contains_hashes_not_prompt_or_credentials() -> None:
    prompt = next(
        item
        for item in load_prompt_manifest(ROOT / "prompts" / "manifest.yaml").prompts
        if item.prompt_id == "review.correctness.python"
    )
    gateway = ModelGateway(
        profiles={
            "review-fast-fixture": ModelProfile(
                profile_id="review-fast-fixture",
                provider="fake",
                model_name="fake-structured-reviewer",
                capabilities=("structured_output",),
                max_input_tokens=32_000,
                max_output_tokens=4_000,
                cost_per_input_token_microusd=0,
                cost_per_output_token_microusd=0,
            )
        },
        provider=StaticFakeProvider(HYPOTHESIS_BATCH),
        repository_root=ROOT,
    )
    result = gateway.invoke_structured(
        profile_id="review-fast-fixture",
        prompt=prompt,
        input_value=PROMPT_INPUT,
        output_model=ReviewHypothesisBatch,
        budget=Budget(
            max_model_tokens=40_000,
            max_tool_calls=0,
            max_cost_microusd=0,
            timeout_seconds=60,
        ),
    )

    serialized = result.metadata.model_dump_json().lower()
    assert "api_key" not in serialized
    assert "return bool(token)" not in serialized
    assert "untrusted-repository-content" not in serialized
