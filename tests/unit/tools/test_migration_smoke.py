import pytest

from tools.migration_smoke import require_disposable_database


def test_migration_smoke_accepts_local_database() -> None:
    require_disposable_database("postgresql+psycopg://user:pass@127.0.0.1/test")


def test_migration_smoke_rejects_remote_database_without_opt_in(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CODEREVIEW_ALLOW_DESTRUCTIVE_MIGRATION_SMOKE", raising=False)

    with pytest.raises(RuntimeError, match="destructive downgrade"):
        require_disposable_database("postgresql+psycopg://user:pass@db.example.test/production")
