from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

ROOT = Path(__file__).resolve().parent.parent


def test_alembic_upgrade_from_empty_database(tmp_path, monkeypatch):
    db_path = tmp_path / "fresh.db"
    monkeypatch.setenv("KOTOBA_DB", str(db_path))

    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    config.set_main_option("sqlalchemy.url", "sqlite:///" + db_path.as_posix())

    command.upgrade(config, "head")

    engine = create_engine("sqlite:///" + db_path.as_posix())
    try:
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        assert {
            "dict_entries",
            "entry_forms",
            "senses",
            "glosses",
            "kanji",
            "sentences",
            "sentence_tokens",
            "vocab_items",
            "cards",
            "reviews",
            "practice_tests",
            "provider_cache",
            "roadmap_progress",
            "settings",
            "alembic_version",
        }.issubset(tables)

        token_columns = {
            column["name"] for column in inspector.get_columns("sentence_tokens")
        }
        assert "pos" in token_columns

        with engine.connect() as connection:
            version = connection.exec_driver_sql(
                "SELECT version_num FROM alembic_version"
            ).scalar_one()
        assert version == "0007_roadmap_progress"
    finally:
        engine.dispose()
