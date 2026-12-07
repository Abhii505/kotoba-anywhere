"""Guided roadmap progress.

Revision ID: 0007_roadmap_progress
Revises: 0006_provider_cache
Create Date: 2026-12-07
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0007_roadmap_progress"
down_revision = "0006_provider_cache"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if "roadmap_progress" not in sa.inspect(bind).get_table_names():
        op.create_table(
            "roadmap_progress",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("level", sa.String(length=8), nullable=False),
            sa.Column("skill", sa.String(length=32), nullable=False),
            sa.Column("item_key", sa.String(length=128), nullable=False),
            sa.Column(
                "status", sa.String(length=16), nullable=False, server_default="completed"
            ),
            sa.Column("note", sa.Text(), nullable=False, server_default=""),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint(
                "level", "skill", "item_key", name="uq_roadmap_progress_level_skill_item"
            ),
        )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_roadmap_progress_level "
        "ON roadmap_progress(level)"
    )


def downgrade() -> None:
    bind = op.get_bind()
    if "roadmap_progress" in sa.inspect(bind).get_table_names():
        op.execute("DROP INDEX IF EXISTS ix_roadmap_progress_level")
        op.drop_table("roadmap_progress")
