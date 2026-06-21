"""Generate or drift-check the deterministic Phase 1 OpenAPI document."""

import argparse
import json
from pathlib import Path

from codereview_mas_api import create_app

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "apps" / "api" / "openapi.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered = json.dumps(create_app().openapi(), indent=2, sort_keys=True) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != rendered:
            print("OpenAPI drift; run python -m tools.generate_openapi")
            return 1
        return 0
    OUTPUT.write_text(rendered, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
