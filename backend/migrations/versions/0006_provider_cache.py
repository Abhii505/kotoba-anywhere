"""Provider enrichment cache lookup indexes.

Revision ID: 0006_provider_cache
Revises: 0005_sentence_lab
Create Date: 2026-12-03
"""

from __future__ import annotations

from alembic import op

revision = "0006_provider_cache"
down_revision = "0005_sentence_lab"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_provider_cache_expires_at "
        "ON provider_cache(expires_at)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_provider_cache_expires_at")
