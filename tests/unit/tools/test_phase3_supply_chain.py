import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tools.generate_phase3_supply_chain import require_current_trivy_db


def _metadata(path: Path, next_update: str) -> Path:
    path.write_text(json.dumps({"NextUpdate": next_update}), encoding="utf-8")
    return path


def test_trivy_db_metadata_accepts_current_cache(tmp_path: Path) -> None:
    metadata = _metadata(tmp_path / "metadata.json", "2099-01-01T00:00:00.123456789Z")

    result = require_current_trivy_db(
        metadata,
        now=datetime(2026, 6, 21, tzinfo=UTC),
    )

    assert result["NextUpdate"] == "2099-01-01T00:00:00.123456789Z"


def test_trivy_db_metadata_rejects_expired_cache(tmp_path: Path) -> None:
    metadata = _metadata(tmp_path / "metadata.json", "2026-06-20T00:00:00.123456789Z")

    with pytest.raises(RuntimeError, match="cache is expired"):
        require_current_trivy_db(
            metadata,
            now=datetime(2026, 6, 21, tzinfo=UTC),
        )
