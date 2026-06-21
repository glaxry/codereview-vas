from pathlib import Path


def test_api_package_has_no_execution_plane_imports() -> None:
    root = Path(__file__).resolve().parents[3] / "apps" / "api" / "src"
    source = "\n".join(path.read_text(encoding="utf-8") for path in root.rglob("*.py"))

    assert "codereview_mas_code_intelligence" not in source
    assert "codereview_mas_workflow" not in source
    assert "subprocess" not in source
