"""SRS card uniqueness and due queue indexes.

Revision ID: 0003_srs_cards
Revises: 0002_vocab_vault
Create Date: 2026-11-30
"""

from __future__ import annotations

from alembic import op

revision = "0003_srs_cards"
down_revision = "0002_vocab_vault"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_cards_vocab_format "
        "ON cards(vocab_item_id, format)"
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_cards_due_at ON cards(due_at)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_cards_due_at")
    op.execute("DROP INDEX IF EXISTS uq_cards_vocab_format")
