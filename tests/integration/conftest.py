import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from codereview_mas_persistence import create_database_engine
from sqlalchemy import Engine

LOCAL_DATABASE_URL = (
    "postgresql+psycopg://codereview_admin:phase0-local-only@127.0.0.1:55432/"
    "codereview_mas?connect_timeout=5"
)


@pytest.fixture(scope="session")
def database_url() -> str:
    return os.environ.get("DATABASE_URL", LOCAL_DATABASE_URL)


@pytest.fixture(scope="session")
def migrated_engine(database_url: str) -> Iterator[Engine]:
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(config, "head")
    engine = create_database_engine(database_url)
    try:
        yield engine
    finally:
        engine.dispose()
