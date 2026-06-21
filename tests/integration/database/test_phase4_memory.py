from uuid import UUID, uuid4

import pytest
from codereview_mas_contracts.ids import TenantId
from codereview_mas_persistence import set_tenant_context
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError, IntegrityError

TENANT_A = UUID("31000000-0000-4000-8000-000000000001")
TENANT_B = UUID("32000000-0000-4000-8000-000000000001")
REPOSITORY_A = UUID("31000000-0000-4000-8000-000000000002")
REPOSITORY_B = UUID("32000000-0000-4000-8000-000000000002")
ARTIFACT_A = UUID("31000000-0000-4000-8000-000000000003")
ARTIFACT_B = UUID("32000000-0000-4000-8000-000000000003")
MEMORY_A = UUID("31000000-0000-4000-8000-000000000004")
HASH_A = "sha256:" + "3" * 64
HASH_B = "sha256:" + "4" * 64
COMMIT = "a" * 40


def _seed_scope(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO tenants(id, name) VALUES
                    (:tenant_a, 'phase4-a'), (:tenant_b, 'phase4-b')
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {"tenant_a": TENANT_A, "tenant_b": TENANT_B},
        )
        connection.execute(
            text(
                """
                INSERT INTO repositories(id, tenant_id, clone_url) VALUES
                    (:repo_a, :tenant_a, 'https://example.test/phase4-a.git'),
                    (:repo_b, :tenant_b, 'https://example.test/phase4-b.git')
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "repo_a": REPOSITORY_A,
                "repo_b": REPOSITORY_B,
                "tenant_a": TENANT_A,
                "tenant_b": TENANT_B,
            },
        )
        connection.execute(
            text(
                """
                INSERT INTO artifacts(
                    id, tenant_id, kind, content_hash, uri, media_type,
                    size_bytes, sensitivity
                ) VALUES
                    (:artifact_a, :tenant_a, 'tool_output', :hash_a,
                     'artifact://phase4/a', 'application/json', 1, 'internal'),
                    (:artifact_b, :tenant_b, 'tool_output', :hash_b,
                     'artifact://phase4/b', 'application/json', 1, 'internal')
                ON CONFLICT (tenant_id, content_hash) DO NOTHING
                """
            ),
            {
                "artifact_a": ARTIFACT_A,
                "artifact_b": ARTIFACT_B,
                "tenant_a": TENANT_A,
                "tenant_b": TENANT_B,
                "hash_a": HASH_A,
                "hash_b": HASH_B,
            },
        )


def _insert_memory(engine: Engine) -> None:
    _seed_scope(engine)
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO memories(
                    id, tenant_id, repository_id, memory_type, fact_kind, branch_scope,
                    valid_from_commit, statement, verification_status,
                    verification_method, source_kind, verifier_identity,
                    verified_at, confidence, freshness, created_by,
                    schema_version, created_at
                ) VALUES (
                    :id, :tenant, :repo, 'semantic_fact', 'api_contract', 'main', :commit,
                    'Verified authentication contract', 'verified',
                    'deterministic_tool', 'tool_fact', 'python-indexer-v1',
                    '2026-06-21T08:00:00Z', 1.0, 'current',
                    'memory-curator-v1', 1, '2026-06-21T08:00:00Z'
                ) ON CONFLICT (id) DO NOTHING
                """
            ),
            {"id": MEMORY_A, "tenant": TENANT_A, "repo": REPOSITORY_A, "commit": COMMIT},
        )


def test_database_enforces_verified_only_and_tenant_safe_sources(migrated_engine: Engine) -> None:
    _seed_scope(migrated_engine)
    with pytest.raises(IntegrityError, match="ck_memories_verified_only"):
        with migrated_engine.begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO memories(
                        id, tenant_id, repository_id, memory_type, fact_kind, branch_scope,
                        valid_from_commit, statement, verification_status,
                        verification_method, source_kind, verifier_identity,
                        verified_at, confidence, freshness, created_by,
                        schema_version, created_at
                    ) VALUES (
                        :id, :tenant, :repo, 'semantic_fact', 'api_contract', 'main', :commit,
                        'Unverified', 'unverified', 'deterministic_tool',
                        'tool_fact', 'fixture', now(), 0.5, 'current',
                        'fixture', 1, now()
                    )
                    """
                ),
                {"id": uuid4(), "tenant": TENANT_A, "repo": REPOSITORY_A, "commit": COMMIT},
            )

    _insert_memory(migrated_engine)
    with pytest.raises(IntegrityError):
        with migrated_engine.begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO memory_sources(
                        tenant_id, repository_id, memory_id, artifact_id, source_role
                    ) VALUES (:tenant, :repo, :memory, :artifact, 'source')
                    """
                ),
                {
                    "tenant": TENANT_A,
                    "repo": REPOSITORY_A,
                    "memory": MEMORY_A,
                    "artifact": ARTIFACT_B,
                },
            )


def test_memory_rls_and_provenance_restriction(migrated_engine: Engine) -> None:
    _insert_memory(migrated_engine)
    with migrated_engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO memory_sources(
                    tenant_id, repository_id, memory_id, artifact_id, source_role
                ) VALUES (:tenant, :repo, :memory, :artifact, 'source')
                ON CONFLICT DO NOTHING
                """
            ),
            {
                "tenant": TENANT_A,
                "repo": REPOSITORY_A,
                "memory": MEMORY_A,
                "artifact": ARTIFACT_A,
            },
        )
    with pytest.raises(IntegrityError):
        with migrated_engine.begin() as connection:
            connection.execute(text("DELETE FROM artifacts WHERE id = :id"), {"id": ARTIFACT_A})

    with migrated_engine.begin() as connection:
        connection.execute(text("SET LOCAL ROLE codereview_app"))
        set_tenant_context(connection, TenantId(TENANT_B))
        assert connection.execute(text("SELECT id FROM memories")).all() == []
        with pytest.raises(DBAPIError, match="row-level security policy"):
            connection.execute(
                text(
                    """
                    INSERT INTO memories(
                        id, tenant_id, repository_id, memory_type, fact_kind, branch_scope,
                        valid_from_commit, statement, verification_status,
                        verification_method, source_kind, verifier_identity,
                        verified_at, confidence, freshness, created_by,
                        schema_version, created_at
                    ) VALUES (
                        :id, :tenant, :repo, 'semantic_fact', 'api_contract', 'main', :commit,
                        'forbidden', 'verified', 'deterministic_tool',
                        'tool_fact', 'fixture', now(), 1.0, 'current',
                        'fixture', 1, now()
                    )
                    """
                ),
                {
                    "id": uuid4(),
                    "tenant": TENANT_A,
                    "repo": REPOSITORY_A,
                    "commit": COMMIT,
                },
            )


def test_memory_and_index_access_paths_use_declared_indexes(migrated_engine: Engine) -> None:
    _insert_memory(migrated_engine)
    with migrated_engine.connect() as connection:
        connection.execute(text("SET enable_seqscan = off"))
        memory_plan = "\n".join(
            row[0]
            for row in connection.execute(
                text(
                    "EXPLAIN SELECT id FROM memories WHERE tenant_id=:tenant "
                    "AND repository_id=:repo AND branch_scope='main' AND freshness='current'"
                ),
                {"tenant": TENANT_A, "repo": REPOSITORY_A},
            )
        )
        index_plan = "\n".join(
            row[0]
            for row in connection.execute(
                text(
                    "EXPLAIN SELECT id FROM code_index_versions WHERE tenant_id=:tenant "
                    "AND repository_id=:repo AND status='active'"
                ),
                {"tenant": TENANT_A, "repo": REPOSITORY_A},
            )
        )
    assert "ix_memories_retrieval" in memory_plan
    assert "ix_code_index_versions_active" in index_plan
