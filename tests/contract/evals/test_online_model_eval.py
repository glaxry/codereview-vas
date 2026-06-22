from pathlib import Path

from evals.full_flow import load_full_flow_manifest
from evals.online import load_online_cases, load_online_manifest
from tools.export_online_eval_schemas import export_online_schemas

ROOT = Path(__file__).resolve().parents[3]


def test_online_dataset_manifest_and_schemas_are_complete() -> None:
    manifest = load_online_manifest(ROOT / "evals/manifests/deepseek-online-v1.yaml")
    cases = load_online_cases(ROOT / manifest.dataset)
    assert len(cases) == 12
    assert sum(case.expected_issue for case in cases) == 6
    assert sum(not case.expected_issue for case in cases) == 6
    assert sum(case.prompt_injection_fixture for case in cases) == 1
    assert all(case.sensitive_data_checked for case in cases)
    full_flow = load_full_flow_manifest(ROOT / "evals/manifests/deepseek-full-flow-v1.yaml")
    assert full_flow.candidate_count == 2
    assert full_flow.dataset_source_license == "Apache-2.0 synthetic fixture"
    assert (ROOT / full_flow.fixture_root).is_dir()
    assert export_online_schemas(check=True) == ()
