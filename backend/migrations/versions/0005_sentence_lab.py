"""Sentence laboratory token metadata and indexes.

Revision ID: 0005_sentence_lab
Revises: 0004_practice_tests
Create Date: 2026-12-01
"""

from __future__ import annotations

from alembic import op

revision = "0005_sentence_lab"
down_revision = "0004_practice_tests"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    columns = {
        row[1]
        for row in bind.exec_driver_sql("PRAGMA table_info(sentence_tokens)").fetchall()
    }
    if "pos" not in columns:
        op.execute("ALTER TABLE sentence_tokens ADD COLUMN pos VARCHAR(64)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_sentences_lang ON sentences(lang)")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_sentence_tokens_entry_id "
        "ON sentence_tokens(entry_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_sentence_tokens_lemma "
        "ON sentence_tokens(lemma)"
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_sentence_tokens_sentence_ord "
        "ON sentence_tokens(sentence_id, ord)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS uq_sentence_tokens_sentence_ord")
    op.execute("DROP INDEX IF EXISTS ix_sentence_tokens_lemma")
    op.execute("DROP INDEX IF EXISTS ix_sentence_tokens_entry_id")
    op.execute("DROP INDEX IF EXISTS ix_sentences_lang")
    bind = op.get_bind()
    columns = {
        row[1]
        for row in bind.exec_driver_sql("PRAGMA table_info(sentence_tokens)").fetchall()
    }
    if "pos" in columns:
        op.execute("ALTER TABLE sentence_tokens DROP COLUMN pos")
