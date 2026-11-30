"""Vocabulary Vault collection links.

Revision ID: 0002_vocab_vault
Revises: 0001_initial
Create Date: 2026-11-30
"""

from __future__ import annotations

from alembic import op

from app import models  # noqa: F401
from app.db import Base

revision = "0002_vocab_vault"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS vocab_collections")
