from pathlib import Path

from codereview_mas_contracts.phase5 import (
    AcpActionAudit,
    AcpActionRequest,
    AcpNegotiationRequest,
    AcpNegotiationResponse,
    AcpUIEvent,
    AcpWorkspaceRef,
)
from codereview_mas_contracts.registry import schema_slug
from jsonschema import Draft202012Validator
from pydantic import ValidationError
from pytest import raises

ROOT = Path(__file__).resolve().parents[3]
MODELS = (
    AcpNegotiationRequest,
    AcpNegotiationResponse,
    AcpWorkspaceRef,
    AcpUIEvent,
    AcpActionRequest,
    AcpActionAudit,
)


def test_phase5_acp_models_have_valid_and_invalid_golden_examples() -> None:
    for model in MODELS:
        slug = schema_slug(model)
        schema_path = ROOT / "packages" / "contracts" / "schemas" / f"{slug}.v1.json"
        validator = Draft202012Validator(model.model_json_schema(mode="validation"))
        valid = ROOT / "packages" / "contracts" / "examples" / f"{slug}.minimal-valid.json"
        invalid = ROOT / "packages" / "contracts" / "examples" / f"{slug}.invalid.json"
        assert schema_path.is_file()
        instance = model.model_validate_json(valid.read_text(encoding="utf-8"))
        validator.validate(instance.model_dump(mode="json"))
        with raises(ValidationError):
            model.model_validate_json(invalid.read_text(encoding="utf-8"))
