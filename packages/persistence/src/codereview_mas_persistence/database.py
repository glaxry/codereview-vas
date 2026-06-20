"""Database connection helpers with transaction-local tenant context."""

from codereview_mas_contracts.ids import TenantId
from sqlalchemy import Connection, Engine, create_engine, text


def create_database_engine(database_url: str) -> Engine:
    return create_engine(database_url, pool_pre_ping=True)


def set_tenant_context(connection: Connection, tenant_id: TenantId) -> None:
    connection.execute(
        text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
        {"tenant_id": str(tenant_id)},
    )
