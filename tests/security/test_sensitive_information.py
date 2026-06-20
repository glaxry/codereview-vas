from pathlib import Path

from tools.check_sensitive_information import scan_repository


def test_sensitive_information_scan_accepts_synthetic_fixture(tmp_path: Path) -> None:
    evaluation = tmp_path / "evals" / "case.jsonl"
    evaluation.parent.mkdir()
    evaluation.write_text('{"annotator":"phase0-reviewer"}\n', encoding="utf-8")

    assert scan_repository(tmp_path) == ()


def test_sensitive_information_scan_detects_high_confidence_token(tmp_path: Path) -> None:
    token = "AK" + "IA" + "A" * 16
    source = tmp_path / "leaked.txt"
    source.write_text(token, encoding="utf-8")

    failures = scan_repository(tmp_path)

    assert len(failures) == 1
    assert "leaked.txt" in failures[0]
