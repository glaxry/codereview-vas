from pathlib import Path

from codereview_mas_model_gateway import load_prompt_manifest, validate_prompt_manifest

ROOT = Path(__file__).resolve().parents[3]


def test_checked_in_prompt_manifest_is_valid() -> None:
    manifest = load_prompt_manifest(ROOT / "prompts" / "manifest.yaml")

    assert validate_prompt_manifest(manifest, ROOT) == ()


def test_template_hash_change_is_detected(tmp_path: Path) -> None:
    manifest = load_prompt_manifest(ROOT / "prompts" / "manifest.yaml")
    entry = manifest.prompts[0]
    template = tmp_path / entry.template
    template.parent.mkdir(parents=True)
    template.write_text("tampered", encoding="utf-8")
    for reference in (entry.input_schema, entry.output_schema, entry.eval_suite):
        path = tmp_path / reference
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}", encoding="utf-8")

    failures = validate_prompt_manifest(manifest, tmp_path)

    assert f"{entry.prompt_id}: template hash mismatch" in failures
