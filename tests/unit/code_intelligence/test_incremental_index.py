from codereview_mas_code_intelligence import IncrementalPythonIndexer
from codereview_mas_contracts.enums import CallEdgeResolution, IndexGenerationStatus
from codereview_mas_contracts.ids import RepositoryId, TenantId

SHA_A = "a" * 40
SHA_B = "b" * 40
FILES = {
    "src/callee.py": b"def verify(token):\n    return bool(token)\n",
    "src/caller.py": b"from .callee import verify\n\ndef login(token):\n    return verify(token)\n",
}


def test_content_hash_incremental_rebuild_and_parser_invalidation() -> None:
    indexer = IncrementalPythonIndexer()
    tenant = TenantId.new()
    repository = RepositoryId.new()
    first = indexer.build_candidate(
        tenant_id=tenant,
        repository_id=repository,
        commit_sha=SHA_A,
        parser_version="python-ast-1.0.0",
        files=FILES,
    )
    first = indexer.validate_and_activate(
        first.index_version_id,
        expected_symbols=frozenset({"src.callee.verify", "src.caller.login"}),
        minimum_recall=1.0,
    )
    assert first.status is IndexGenerationStatus.ACTIVE
    assert any(edge.resolution_method is CallEdgeResolution.PYTHON_AST for edge in first.edges)

    changed = dict(FILES)
    changed["src/caller.py"] = FILES["src/caller.py"] + b"\ndef logout():\n    return missing()\n"
    second = indexer.build_candidate(
        tenant_id=tenant,
        repository_id=repository,
        commit_sha=SHA_B,
        parser_version="python-ast-1.0.0",
        files=changed,
    )
    assert second.rebuilt_paths == ("src/caller.py",)
    assert second.reused_paths == ("src/callee.py",)
    assert any(edge.resolution_method is CallEdgeResolution.UNRESOLVED for edge in second.edges)

    upgraded = indexer.build_candidate(
        tenant_id=tenant,
        repository_id=repository,
        commit_sha=SHA_B,
        parser_version="python-ast-2.0.0",
        files=changed,
    )
    assert set(upgraded.rebuilt_paths) == set(changed)
    assert upgraded.reused_paths == ()


def test_failed_candidate_keeps_old_index_and_rollback_is_atomic() -> None:
    indexer = IncrementalPythonIndexer()
    tenant = TenantId.new()
    repository = RepositoryId.new()
    first = indexer.build_candidate(
        tenant_id=tenant,
        repository_id=repository,
        commit_sha=SHA_A,
        parser_version="python-ast-1.0.0",
        files=FILES,
    )
    active = indexer.validate_and_activate(
        first.index_version_id,
        expected_symbols=frozenset({"src.callee.verify"}),
        minimum_recall=1.0,
    )
    candidate = indexer.build_candidate(
        tenant_id=tenant,
        repository_id=repository,
        commit_sha=SHA_B,
        parser_version="python-ast-1.0.0",
        files={"src/caller.py": FILES["src/caller.py"]},
    )
    failed = indexer.validate_and_activate(
        candidate.index_version_id,
        expected_symbols=frozenset({"src.callee.verify"}),
        minimum_recall=1.0,
    )
    assert failed.status is IndexGenerationStatus.FAILED
    assert indexer.active(tenant, repository) == active
    assert indexer.rollback(first.index_version_id).status is IndexGenerationStatus.ACTIVE


def test_symbol_recall_at_k_uses_active_tenant_repository_index() -> None:
    indexer = IncrementalPythonIndexer()
    tenant = TenantId.new()
    repository = RepositoryId.new()
    candidate = indexer.build_candidate(
        tenant_id=tenant,
        repository_id=repository,
        commit_sha=SHA_A,
        parser_version="python-ast-1.0.0",
        files=FILES,
    )
    indexer.validate_and_activate(
        candidate.index_version_id,
        expected_symbols=frozenset(),
        minimum_recall=1.0,
    )
    results = indexer.search_symbols(tenant, repository, "verify", top_k=1)
    assert results[0].qualified_name == "src.callee.verify"
    assert indexer.search_symbols(TenantId.new(), repository, "verify", top_k=1) == ()
