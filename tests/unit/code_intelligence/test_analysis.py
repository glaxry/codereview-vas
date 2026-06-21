from pathlib import Path

from codereview_mas_code_intelligence import (
    AnalysisLimits,
    SafeGitRepository,
    analyze_python_changes,
)
from codereview_mas_contracts.enums import ContextRelation, TrustLabel
from codereview_mas_contracts.ids import RepositoryId, TaskId, TenantId

from tests.helpers.git_fixture import create_pr_repository

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "python_pr"


def test_python_change_analysis_finds_changed_symbol_and_bounded_context(tmp_path: Path) -> None:
    path, base_sha, head_sha = create_pr_repository(tmp_path, FIXTURES / "defect")
    repository = SafeGitRepository(path, allowed_roots=(tmp_path,))

    result = analyze_python_changes(
        repository,
        tenant_id=TenantId.new(),
        task_id=TaskId.new(),
        repository_id=RepositoryId.new(),
        base_ref=base_sha,
        head_ref=head_sha,
        limits=AnalysisLimits(max_context_bytes=1024),
    )

    assert result.change_set.base_sha == base_sha
    assert result.change_set.head_sha == head_sha
    assert result.change_set.files[0].path == "src/auth.py"
    assert result.change_set.changed_symbols[0].qualified_name == "src.auth.authenticate"
    assert result.sources[0].relation is ContextRelation.CHANGED_SYMBOL
    assert result.sources[0].trust is TrustLabel.UNTRUSTED_REPOSITORY_CONTENT
    assert b"return True" in result.sources[0].content
    assert sum(len(source.content) for source in result.sources) <= 1024


def test_analysis_of_no_defect_refactor_remains_deterministic(tmp_path: Path) -> None:
    path, base_sha, head_sha = create_pr_repository(tmp_path, FIXTURES / "refactor")
    repository = SafeGitRepository(path, allowed_roots=(tmp_path,))
    tenant_id = TenantId.new()
    task_id = TaskId.new()
    repository_id = RepositoryId.new()
    limits = AnalysisLimits()

    first = analyze_python_changes(
        repository,
        tenant_id=tenant_id,
        task_id=task_id,
        repository_id=repository_id,
        base_ref=base_sha,
        head_ref=head_sha,
        limits=limits,
    )
    second = analyze_python_changes(
        repository,
        tenant_id=tenant_id,
        task_id=task_id,
        repository_id=repository_id,
        base_ref=base_sha,
        head_ref=head_sha,
        limits=limits,
    )

    assert first == second


def test_analysis_enforces_symbol_and_graph_depth_budgets(tmp_path: Path) -> None:
    fixture = tmp_path / "fixture"
    base = fixture / "base" / "src"
    head = fixture / "head" / "src"
    base.mkdir(parents=True)
    head.mkdir(parents=True)
    base_source = (
        "def helper() -> int:\n    return 1\n\ndef caller() -> int:\n    return helper()\n"
    )
    head_source = (
        "def helper() -> int:\n    return 2\n\ndef caller() -> int:\n    return helper() + 1\n"
    )
    (base / "module.py").write_text(base_source, encoding="utf-8")
    (head / "module.py").write_text(head_source, encoding="utf-8")
    path, base_sha, head_sha = create_pr_repository(tmp_path / "work", fixture)
    repository = SafeGitRepository(path, allowed_roots=(tmp_path,))
    tenant_id = TenantId.new()
    task_id = TaskId.new()
    repository_id = RepositoryId.new()

    symbol_limited = analyze_python_changes(
        repository,
        tenant_id=tenant_id,
        task_id=task_id,
        repository_id=repository_id,
        base_ref=base_sha,
        head_ref=head_sha,
        limits=AnalysisLimits(max_symbols=1),
    )
    no_expansion = analyze_python_changes(
        repository,
        tenant_id=tenant_id,
        task_id=task_id,
        repository_id=repository_id,
        base_ref=base_sha,
        head_ref=head_sha,
        limits=AnalysisLimits(max_graph_depth=0),
    )

    assert len(symbol_limited.sources) == 1
    assert len(symbol_limited.change_set.changed_symbols) == 1
    assert no_expansion.change_set.impact_edges == ()
