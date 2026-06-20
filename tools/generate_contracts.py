"""Generate deterministic JSON Schema and Golden examples from Pydantic models."""

import argparse
import json
from pathlib import Path

from codereview_mas_contracts.registry import CONTRACT_MODELS, schema_slug

from .sample_contracts import SAMPLES

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "packages" / "contracts" / "schemas"
EXAMPLE_DIR = ROOT / "packages" / "contracts" / "examples"


def _json_text(value: object) -> str:
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def _write_or_check(path: Path, content: str, check: bool) -> bool:
    if check:
        return path.exists() and path.read_text(encoding="utf-8") == content
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    return True


def generate(check: bool) -> list[Path]:
    failures: list[Path] = []
    samples_by_name = {sample.__class__.__name__: sample for sample in SAMPLES}
    for model in CONTRACT_MODELS:
        slug = schema_slug(model)
        schema = model.model_json_schema(mode="validation")
        schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
        schema["$id"] = f"https://schemas.codereview-mas.dev/contracts/{slug}/1.0.0"
        if not _write_or_check(SCHEMA_DIR / f"{slug}.v1.json", _json_text(schema), check):
            failures.append(SCHEMA_DIR / f"{slug}.v1.json")

        sample = samples_by_name[model.__name__]
        valid = sample.model_dump(mode="json")
        invalid = dict(valid)
        invalid["unexpected_phase0_field"] = True
        outputs = {
            f"{slug}.minimal-valid.json": valid,
            f"{slug}.full-valid.json": valid,
            f"{slug}.invalid.json": invalid,
        }
        for filename, payload in outputs.items():
            path = EXAMPLE_DIR / filename
            if not _write_or_check(path, _json_text(payload), check):
                failures.append(path)
    return failures


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    failures = generate(check=args.check)
    if failures:
        for failure in failures:
            print(f"drift: {failure.relative_to(ROOT)}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
