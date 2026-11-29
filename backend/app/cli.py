"""Small operational CLI for the backend."""

from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path

from .db import default_db_path, get_database_url
from .services.ingest_jmdict import ingest_jmdict

_ROOT = Path(__file__).resolve().parent.parent


def _db_path(raw: str | None) -> Path:
    if raw:
        return Path(raw)
    env = os.environ.get("KOTOBA_DB")
    return Path(env) if env else default_db_path()


def _alembic_config():
    from alembic.config import Config

    config = Config(str(_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(_ROOT / "migrations"))
    config.set_main_option("sqlalchemy.url", get_database_url())
    return config


def cmd_init_db(_args: argparse.Namespace) -> None:
    from alembic import command

    command.upgrade(_alembic_config(), "head")
    print(f"Database ready: {get_database_url()}")


def cmd_ingest(args: argparse.Namespace) -> None:
    result = ingest_jmdict(
        path=Path(args.path),
        db_path=_db_path(args.db),
        limit=args.limit,
        replace=args.replace,
    )
    for key, value in result.items():
        print(f"{key}: {value}")


def cmd_stats(args: argparse.Namespace) -> None:
    path = _db_path(args.db)
    if not path.exists():
        raise SystemExit(f"Database not found: {path}")
    conn = sqlite3.connect(str(path))
    try:
        for table in (
            "dict_entries",
            "entry_forms",
            "senses",
            "glosses",
            "kanji",
            "sentences",
            "vocab_items",
            "cards",
        ):
            try:
                count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            except sqlite3.OperationalError:
                count = "missing"
            print(f"{table}: {count}")
    finally:
        conn.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    init_db = sub.add_parser("init-db", help="Create or upgrade the SQLite schema")
    init_db.set_defaults(func=cmd_init_db)

    ingest = sub.add_parser("ingest-jmdict", help="Load JMdict_e.gz into SQLite")
    ingest.add_argument("--path", default=str(_ROOT / "data" / "JMdict_e.gz"))
    ingest.add_argument("--db", default=None)
    ingest.add_argument("--limit", type=int, default=None)
    ingest.add_argument("--replace", action="store_true")
    ingest.set_defaults(func=cmd_ingest)

    stats = sub.add_parser("stats", help="Show row counts")
    stats.add_argument("--db", default=None)
    stats.set_defaults(func=cmd_stats)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
