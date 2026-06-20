"""Exercise initial downgrade and re-upgrade against a disposable PostgreSQL database."""

import os

from alembic import command
from alembic.config import Config
from sqlalchemy.engine import make_url

LOCAL_DATABASE_URL = (
    "postgresql+psycopg://codereview_admin:phase0-local-only@127.0.0.1:55432/"
    "codereview_mas?connect_timeout=5"
)


def require_disposable_database(database_url: str) -> None:
    url = make_url(database_url)
    explicitly_allowed = os.environ.get("CODEREVIEW_ALLOW_DESTRUCTIVE_MIGRATION_SMOKE") == "1"
    if url.host not in {"127.0.0.1", "localhost", "::1"} and not explicitly_allowed:
        raise RuntimeError(
            "migration smoke performs a destructive downgrade; use a local disposable database "
            "or set CODEREVIEW_ALLOW_DESTRUCTIVE_MIGRATION_SMOKE=1 explicitly"
        )


def main() -> int:
    database_url = os.environ.get("DATABASE_URL", LOCAL_DATABASE_URL)
    require_disposable_database(database_url)
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
