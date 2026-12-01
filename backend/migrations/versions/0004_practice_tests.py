"""Imported JLPT practice tests and attempts.

Revision ID: 0004_practice_tests
Revises: 0003_srs_cards
Create Date: 2026-12-01
"""

from __future__ import annotations

from alembic import op

from app import models  # noqa: F401
from app.db import Base

revision = "0004_practice_tests"
down_revision = "0003_srs_cards"
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS practice_attempts")
    op.execute("DROP TABLE IF EXISTS practice_tests")
