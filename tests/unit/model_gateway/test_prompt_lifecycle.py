import pytest
from codereview_mas_model_gateway import load_prompt_manifest

from tools.validate_prompt_manifest import ROOT


def test_prompt_assignment_is_stable_and_recorded_version_is_resolvable() -> None:
    manifest = load_prompt_manifest(ROOT / "prompts" / "manifest.yaml")

    first = manifest.assign_active("review.correctness.python", "tenant/task-123")
    retry = manifest.assign_active("review.correctness.python", "tenant/task-123")
    retained = manifest.resolve(first.prompt_id, first.version)

    assert first == retry == retained


def test_missing_retained_prompt_fails_explicitly() -> None:
    manifest = load_prompt_manifest(ROOT / "prompts" / "manifest.yaml")

    with pytest.raises(LookupError, match="retained Prompt not found"):
        manifest.resolve("review.correctness.python", "99.0.0")
