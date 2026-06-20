from uuid import UUID

import pytest
from codereview_mas_contracts.ids import TenantId
from codereview_mas_persistence import set_tenant_context
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError

TENANT_A = TenantId(UUID("10000000-0000-4000-8000-000000000001"))
TENANT_B = TenantId(UUID("20000000-0000-4000-8000-000000000001"))
REPOSITORY_A = UUID("10000000-0000-4000-8000-000000000002")
REPOSITORY_B = UUID("20000000-0000-4000-8000-000000000002")


def _seed_tenants(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO tenants(id, name) VALUES
                    (:tenant_a, 'tenant-a'), (:tenant_b, 'tenant-b')
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {"tenant_a": TENANT_A.root, "tenant_b": TENANT_B.root},
        )
        connection.execute(
            text(
                """
                INSERT INTO repositories(id, tenant_id, clone_url) VALUES
                    (:repo_a, :tenant_a, 'https://example.test/a.git'),
                    (:repo_b, :tenant_b, 'https://example.test/b.git')
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "repo_a": REPOSITORY_A,
                "repo_b": REPOSITORY_B,
                "tenant_a": TENANT_A.root,
                "tenant_b": TENANT_B.root,
            },
        )


def test_application_role_can_only_read_current_tenant(migrated_engine: Engine) -> None:
    _seed_tenants(migrated_engine)
    with migrated_engine.begin() as connection:
        connection.execute(text("SET LOCAL ROLE codereview_app"))
        set_tenant_context(connection, TENANT_A)
        rows = connection.execute(text("SELECT tenant_id, id FROM repositories")).all()

    assert [(row.tenant_id, row.id) for row in rows] == [(TENANT_A.root, REPOSITORY_A)]


def test_application_role_cannot_write_another_tenant(migrated_engine: Engine) -> None:
    _seed_tenants(migrated_engine)
    with pytest.raises(DBAPIError, match="row-level security policy"):
        with migrated_engine.begin() as connection:
            connection.execute(text("SET LOCAL ROLE codereview_app"))
            set_tenant_context(connection, TENANT_A)
            connection.execute(
                text(
                    """
                    INSERT INTO repositories(id, tenant_id, clone_url)
                    VALUES (:id, :tenant_id, 'https://example.test/forbidden.git')
                    """
                ),
                {
                    "id": UUID("20000000-0000-4000-8000-000000000003"),
                    "tenant_id": TENANT_B.root,
                },
            )
