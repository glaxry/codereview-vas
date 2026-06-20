from pathlib import Path

import pytest
from codereview_mas_contracts.common import CodeLocation
from codereview_mas_model_gateway.prompt_manifest import PromptEntry, PromptStatus
from pydantic import ValidationError


def test_code_location_rejects_repository_escape() -> None:
    with pytest.raises(ValidationError, match="traversal-free"):
        CodeLocation(
            path="../../host-secret",
            start_line=1,
            end_line=1,
            content_hash="sha256:" + "a" * 64,
        )


def test_prompt_manifest_rejects_repository_escape() -> None:
    with pytest.raises(ValidationError, match="repository-relative"):
        PromptEntry(
            prompt_id="phase0.escape-test",
            version="1.0.0",
            owner="security",
            input_schema=str(Path("..") / "secret.json"),
            output_schema="schemas/output.json",
            template="prompts/template.txt",
            template_hash="sha256:" + "a" * 64,
            compatible_model_profiles=("fixture",),
            eval_suite="evals/smoke.yaml",
            status=PromptStatus.DRAFT,
        )
