"""Initial schema plus FTS5 search tables.

Revision ID: 0001_initial
Revises:
Create Date: 2026-11-28
"""

from __future__ import annotations

from alembic import op

from app import models  # noqa: F401
from app.db import Base

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())
    op.execute(
        "CREATE VIRTUAL TABLE IF NOT EXISTS forms_fts "
        "USING fts5(entry_id UNINDEXED, text, reading, tokenize='trigram')"
    )
    op.execute(
        "CREATE VIRTUAL TABLE IF NOT EXISTS gloss_fts "
        "USING fts5(entry_id UNINDEXED, text, tokenize='unicode61')"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_glosses_text_lower ON glosses(lower(text))"
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS forms_fts")
    op.execute("DROP TABLE IF EXISTS gloss_fts")
    Base.metadata.drop_all(bind=op.get_bind())
