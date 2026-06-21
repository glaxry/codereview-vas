"""Preserve verification provenance when a Patch candidate is deleted.

Revision ID: 20260621_1200
Revises: 20260620_0001

The upgrade is metadata-only and takes a short ACCESS EXCLUSIVE lock while the
foreign key is replaced. It performs no row rewrite or backfill. The downgrade
restores the historical cascade and is therefore unsafe when candidate deletion
is possible; production rollback should prefer forward recovery.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20260621_1200"
down_revision: str | None = "20260620_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint(
        "fk_verification_candidate",
        "verification_runs",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_verification_candidate",
        "verification_runs",
        "patch_candidates",
        ["tenant_id", "task_id", "candidate_id", "base_sha"],
        ["tenant_id", "task_id", "id", "base_sha"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_verification_candidate",
        "verification_runs",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "fk_verification_candidate",
        "verification_runs",
        "patch_candidates",
        ["tenant_id", "task_id", "candidate_id", "base_sha"],
        ["tenant_id", "task_id", "id", "base_sha"],
        ondelete="CASCADE",
    )
