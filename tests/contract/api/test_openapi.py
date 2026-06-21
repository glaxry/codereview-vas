import json
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from codereview_mas_api import create_app

ROOT = Path(__file__).resolve().parents[3]
OPENAPI = ROOT / "apps" / "api" / "openapi.json"


def test_checked_in_openapi_matches_fastapi_and_has_unique_operation_ids() -> None:
    checked_in = cast(Mapping[str, object], json.loads(OPENAPI.read_text(encoding="utf-8")))
    generated = create_app().openapi()

    assert checked_in == generated
    paths = cast(Mapping[str, Mapping[str, Mapping[str, object]]], generated["paths"])
    operation_ids = [
        str(operation["operationId"])
        for methods in paths.values()
        for method, operation in methods.items()
        if method in {"get", "post", "put", "patch", "delete"}
    ]
    assert len(operation_ids) == len(set(operation_ids))
    assert "/api/v2/webhooks/github" in paths
    assert "/api/v2/artifacts/{artifact_id}" in paths
    assert "/api/v2/reviews/{task_id}/patches" in paths
    assert "/api/v2/reviews/{task_id}/verifications" in paths
    components = cast(Mapping[str, object], generated["components"])
    assert "HTTPBearer" in cast(Mapping[str, object], components["securitySchemes"])


def test_control_plane_create_schema_contains_no_repository_path() -> None:
    schema = create_app().openapi()
    components = cast(Mapping[str, object], schema["components"])
    schemas = cast(Mapping[str, Mapping[str, object]], components["schemas"])
    request = schemas["CreateReviewRequest"]
    properties = cast(Mapping[str, object], request["properties"])

    assert "repository_id" in properties
    assert "repository_path" not in properties
    assert "clone_url" not in properties
