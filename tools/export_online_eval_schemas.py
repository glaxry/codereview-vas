"""Generate or drift-check internal online-evaluation JSON Schemas."""

import argparse
import json
from pathlib import Path

from pydantic import BaseModel

from evals.full_flow import OnlinePatchInput, OnlinePatchOutput
from evals.online import OnlineReviewInput, OnlineReviewOutput

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS: tuple[tuple[str, type[BaseModel]], ...] = (
    ("deepseek-review-input.v1.json", OnlineReviewInput),
    ("deepseek-review-output.v1.json", OnlineReviewOutput),
    ("deepseek-patch-input.v1.json", OnlinePatchInput),
    ("deepseek-patch-output.v1.json", OnlinePatchOutput),
)


def _render(model: type[BaseModel]) -> str:
    return json.dumps(model.model_json_schema(mode="validation"), indent=2, sort_keys=True) + "\n"


def export_online_schemas(*, check: bool) -> tuple[str, ...]:
    root = ROOT / "evals/schemas"
    failures: list[str] = []
    for name, model in SCHEMAS:
        path = root / name
        rendered = _render(model)
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != rendered:
                failures.append(name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(rendered, encoding="utf-8", newline="\n")
    return tuple(failures)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    failures = export_online_schemas(check=args.check)
    if failures:
        print("online evaluation Schema drift: " + ", ".join(failures))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
