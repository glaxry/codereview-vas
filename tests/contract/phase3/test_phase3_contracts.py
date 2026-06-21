import json
from pathlib import Path
from typing import cast

import pytest
from codereview_mas_contracts import CheckResult, VerificationFailureKind
from pydantic import ValidationError


def _check_payload() -> dict[str, object]:
    verification = json.loads(
        Path("packages/contracts/examples/verification-result.full-valid.json").read_text(
            encoding="utf-8"
        )
    )
    return cast(dict[str, object], verification["checks"][0])


def test_suspected_flaky_requires_explicit_flaky_failure_kind() -> None:
    payload = _check_payload()
    payload["status"] = "suspected_flaky"
    payload["kind"] = "flaky_rerun"
    payload["failure_kind"] = None

    with pytest.raises(ValidationError):
        CheckResult.model_validate(payload)

    payload["failure_kind"] = VerificationFailureKind.FLAKY
    check = CheckResult.model_validate(payload)
    assert check.failure_kind is VerificationFailureKind.FLAKY


def test_verification_schema_contains_phase3_fact_kinds() -> None:
    schema = json.loads(
        Path("packages/contracts/schemas/verification-result.v1.json").read_text(encoding="utf-8")
    )
    serialized = json.dumps(schema, sort_keys=True)

    for value in (
        "dependency_scan",
        "secret_scan",
        "sbom",
        "static_security",
        "touched_mutation",
        "property_test",
        "differential_test",
        "flaky_rerun",
        "suspected_flaky",
        "security",
        "flaky",
    ):
        assert f'"{value}"' in serialized
