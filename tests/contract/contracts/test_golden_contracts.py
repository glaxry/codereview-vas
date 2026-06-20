import json
from collections.abc import Mapping
from pathlib import Path
from typing import cast

import pytest
from codereview_mas_contracts.registry import CONTRACT_MODELS, schema_slug
from jsonschema import Draft202012Validator
from pydantic import BaseModel, ValidationError

ROOT = Path(__file__).resolve().parents[3]
SCHEMA_DIR = ROOT / "packages" / "contracts" / "schemas"
EXAMPLE_DIR = ROOT / "packages" / "contracts" / "examples"


def _load_object(path: Path) -> object:
    return cast(object, json.loads(path.read_text(encoding="utf-8")))


def _load_schema(path: Path) -> Mapping[str, object]:
    return cast(Mapping[str, object], json.loads(path.read_text(encoding="utf-8")))


@pytest.mark.parametrize("model", CONTRACT_MODELS, ids=lambda model: model.__name__)
def test_schema_and_golden_examples(model: type[BaseModel]) -> None:
    slug = schema_slug(model)
    schema = _load_schema(SCHEMA_DIR / f"{slug}.v1.json")
    validator = Draft202012Validator(schema)

    for variant in ("minimal-valid", "full-valid"):
        payload = _load_object(EXAMPLE_DIR / f"{slug}.{variant}.json")
        model.model_validate(payload)
        assert not list(validator.iter_errors(payload))

    invalid = _load_object(EXAMPLE_DIR / f"{slug}.invalid.json")
    with pytest.raises(ValidationError):
        model.model_validate(invalid)
    assert list(validator.iter_errors(invalid))


def test_checked_in_contract_artifacts_have_no_drift() -> None:
    from tools.generate_contracts import generate

    assert generate(check=True) == []
