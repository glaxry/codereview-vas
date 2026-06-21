from codereview_mas_persistence.schema import TENANT_OWNED_TABLES
from sqlalchemy import Engine, inspect, text

EXPECTED_TABLES = {
    "alembic_version",
    "artifacts",
    "code_index_edges",
    "code_index_shards",
    "code_index_versions",
    "event_outbox",
    "evidence_links",
    "issues",
    "memories",
    "memory_conflict_members",
    "memory_conflict_sets",
    "memory_sources",
    "memory_subjects",
    "memory_supersedes",
    "patch_candidates",
    "policy_decision_verifications",
    "policy_decisions",
    "repositories",
    "repository_snapshots",
    "review_tasks",
    "task_events",
    "task_index_usages",
    "task_memory_usages",
    "tenants",
    "verification_runs",
}


def test_clean_database_is_at_alembic_head(migrated_engine: Engine) -> None:
    with migrated_engine.connect() as connection:
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == (
            "20260621_1800"
        )


def test_expected_tables_constraints_and_indexes_exist(migrated_engine: Engine) -> None:
    inspector = inspect(migrated_engine)
    assert set(inspector.get_table_names()) == EXPECTED_TABLES

    task_event_indexes = {index["name"] for index in inspector.get_indexes("task_events")}
    assert "ix_task_events_task_sequence" in task_event_indexes
    assert "ix_task_events_created_at" in task_event_indexes

    for table in TENANT_OWNED_TABLES:
        columns = {column["name"]: column for column in inspector.get_columns(table.name)}
        assert "tenant_id" in columns
        assert columns["tenant_id"]["nullable"] is False


def test_rls_is_enabled_and_forced(migrated_engine: Engine) -> None:
    with migrated_engine.connect() as connection:
        rows = connection.execute(
            text(
                """
                SELECT relname, relrowsecurity, relforcerowsecurity
                FROM pg_class
                WHERE relname = ANY(:table_names)
                ORDER BY relname
                """
            ),
            {"table_names": ["tenants", *(table.name for table in TENANT_OWNED_TABLES)]},
        ).all()

    assert rows
    assert all(row.relrowsecurity and row.relforcerowsecurity for row in rows)


def test_rls_policies_and_application_role_are_tenant_scoped(migrated_engine: Engine) -> None:
    expected_tables = {"tenants", *(table.name for table in TENANT_OWNED_TABLES)}
    with migrated_engine.connect() as connection:
        policies = connection.execute(
            text(
                """
                SELECT tablename, qual, with_check
                FROM pg_policies
                WHERE schemaname = 'public'
                """
            )
        ).all()
        role = connection.execute(
            text(
                """
                SELECT rolsuper, rolbypassrls
                FROM pg_roles
                WHERE rolname = 'codereview_app'
                """
            )
        ).one()

    assert {row.tablename for row in policies} == expected_tables
    assert all("app.tenant_id" in row.qual for row in policies)
    assert all("app.tenant_id" in row.with_check for row in policies)
    assert role.rolsuper is False
    assert role.rolbypassrls is False
