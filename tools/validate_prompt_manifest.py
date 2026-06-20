"""Validate the checked-in Prompt manifest and referenced artifacts."""

from pathlib import Path

from codereview_mas_model_gateway import load_prompt_manifest, validate_prompt_manifest

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    manifest = load_prompt_manifest(ROOT / "prompts" / "manifest.yaml")
    failures = validate_prompt_manifest(manifest, ROOT)
    for failure in failures:
        print(failure)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
