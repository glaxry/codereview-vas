from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_offline_gates_never_invoke_paid_online_evaluation() -> None:
    gate_paths = tuple(ROOT.glob("tools/phase*_gate.py"))
    assert gate_paths
    for path in gate_paths:
        assert "run_online_model_eval" not in path.read_text(encoding="utf-8")
        assert "run_online_full_flow_eval" not in path.read_text(encoding="utf-8")
    runner = (ROOT / "evals/runner.py").read_text(encoding="utf-8")
    assert "deepseek-online" not in runner


def test_online_reports_and_environment_secrets_are_ignored() -> None:
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in ignore
    assert "evals/reports/generated/" in ignore
