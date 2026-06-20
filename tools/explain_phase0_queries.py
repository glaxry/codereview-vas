"""Verify that Phase 0 access-pattern indexes can serve their target queries."""

import os
from collections.abc import Mapping

from sqlalchemy import Connection, create_engine, text

from tools.migration_smoke import LOCAL_DATABASE_URL


def _assert_plan_uses(
    connection: Connection,
    query: str,
    parameters: Mapping[str, object],
    index_name: str,
) -> None:
    plan = "\n".join(
        row[0] for row in connection.execute(text(f"EXPLAIN (COSTS OFF) {query}"), parameters).all()
    )
    if index_name not in plan:
        raise RuntimeError(f"expected {index_name} in query plan:\n{plan}")


def main() -> int:
    engine = create_engine(os.environ.get("DATABASE_URL", LOCAL_DATABASE_URL))
    try:
        with engine.begin() as connection:
            connection.execute(text("SET LOCAL enable_seqscan = off"))
            task_id = connection.execute(
                text("SELECT task_id FROM task_events LIMIT 1")
            ).scalar_one()
            _assert_plan_uses(
                connection,
                "SELECT * FROM task_events WHERE task_id = :task_id ORDER BY sequence",
                {"task_id": task_id},
                "ix_task_events_task_sequence",
            )
            _assert_plan_uses(
                connection,
                "SELECT * FROM event_outbox WHERE published_at IS NULL "
                "ORDER BY created_at LIMIT 100",
                {},
                "ix_event_outbox_unpublished",
            )
            issue = connection.execute(
                text("SELECT tenant_id, repository_id, fingerprint FROM issues LIMIT 1")
            ).one()
            _assert_plan_uses(
                connection,
                "SELECT * FROM issues WHERE tenant_id = :tenant_id "
                "AND repository_id = :repository_id AND fingerprint = :fingerprint",
                dict(issue._mapping),
                "ix_issues_history",
            )
            candidate_id = connection.execute(
                text("SELECT candidate_id FROM verification_runs LIMIT 1")
            ).scalar_one()
            _assert_plan_uses(
                connection,
                "SELECT * FROM verification_runs WHERE candidate_id = :candidate_id "
                "ORDER BY started_at DESC",
                {"candidate_id": candidate_id},
                "ix_verification_runs_candidate_started",
            )
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
