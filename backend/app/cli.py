"""Small operational CLI for the backend."""

from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path

from .db import create_db_engine, default_db_path, get_database_url
from .services.ingest_jlpt import ingest_jlpt
from .services.ingest_jmdict import ingest_jmdict
from .services.ingest_jtest4you import import_n5
from .services.ingest_kanji import ingest_kanjidic, ingest_kanjivg, link_kanji_words
from .services.ingest_tatoeba import ingest_tatoeba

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
            "kanji_components",
            "word_kanji",
            "sentences",
            "vocab_items",
            "cards",
            "practice_tests",
            "practice_attempts",
            "sentence_tokens",
            "sentence_links",
        ):
            try:
                count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            except sqlite3.OperationalError:
                count = "missing"
            print(f"{table}: {count}")
    finally:
        conn.close()


def cmd_ingest_jlpt(args: argparse.Namespace) -> None:
    from sqlalchemy.orm import sessionmaker

    path = _db_path(args.db)
    engine = create_db_engine("sqlite:///" + path.as_posix())
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    try:
        with factory() as session:
            result = ingest_jlpt(
                session,
                Path(args.path),
                replace=args.replace,
            )
    finally:
        engine.dispose()

    for key, value in result.items():
        print(f"{key}: {value}")


def cmd_ingest_kanjidic(args: argparse.Namespace) -> None:
    result = ingest_kanjidic(
        path=Path(args.path),
        db_path=_db_path(args.db),
        limit=args.limit,
        replace=args.replace,
    )
    for key, value in result.items():
        print(f"{key}: {value}")


def cmd_ingest_kanjivg(args: argparse.Namespace) -> None:
    result = ingest_kanjivg(
        path=Path(args.path),
        db_path=_db_path(args.db),
        output_dir=Path(args.output),
        limit=args.limit,
        replace=args.replace,
    )
    for key, value in result.items():
        print(f"{key}: {value}")


def cmd_link_kanji_words(args: argparse.Namespace) -> None:
    result = link_kanji_words(db_path=_db_path(args.db))
    for key, value in result.items():
        print(f"{key}: {value}")


def cmd_import_jtest4you(args: argparse.Namespace) -> None:
    from sqlalchemy.orm import sessionmaker

    path = _db_path(args.db)
    engine = create_db_engine("sqlite:///" + path.as_posix())
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    try:
        with factory() as session:
            result = import_n5(session, limit=args.limit)
    finally:
        engine.dispose()

    for key in ("fetched", "created", "updated", "skipped"):
        print(f"{key}: {result[key]}")
    for error in result["errors"]:
        print(f"skipped: {error}")


def cmd_ingest_tatoeba(args: argparse.Namespace) -> None:
    from sqlalchemy.orm import sessionmaker

    path = _db_path(args.db)
    engine = create_db_engine("sqlite:///" + path.as_posix())
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    try:
        with factory() as session:
            result = ingest_tatoeba(
                session,
                Path(args.sentences),
                translations_path=Path(args.translations) if args.translations else None,
                links_path=Path(args.links) if args.links else None,
                limit=None if args.limit == 0 else args.limit,
                replace=args.replace,
            )
    finally:
        engine.dispose()

    for key, value in result.items():
        print(f"{key}: {value}")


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

    jlpt = sub.add_parser(
        "ingest-jlpt",
        help="Apply OpenJLPT N5-N1 vocabulary levels to JMdict entries",
    )
    jlpt.add_argument("--path", default=str(_ROOT / "data" / "openjlpt"))
    jlpt.add_argument("--db", default=None)
    jlpt.add_argument("--replace", action="store_true")
    jlpt.set_defaults(func=cmd_ingest_jlpt)

    kanjidic = sub.add_parser("ingest-kanjidic", help="Load KANJIDIC2 into SQLite")
    kanjidic.add_argument("--path", default=str(_ROOT / "data" / "kanjidic2.xml.gz"))
    kanjidic.add_argument("--db", default=None)
    kanjidic.add_argument("--limit", type=int, default=None)
    kanjidic.add_argument("--replace", action="store_true")
    kanjidic.set_defaults(func=cmd_ingest_kanjidic)

    kanjivg = sub.add_parser(
        "ingest-kanjivg", help="Extract KanjiVG SVGs and components"
    )
    kanjivg.add_argument("--path", default=str(_ROOT / "data" / "kanjivg-all.zip"))
    kanjivg.add_argument("--output", default=str(_ROOT / "data" / "kanjivg"))
    kanjivg.add_argument("--db", default=None)
    kanjivg.add_argument("--limit", type=int, default=None)
    kanjivg.add_argument("--replace", action="store_true")
    kanjivg.set_defaults(func=cmd_ingest_kanjivg)

    link = sub.add_parser(
        "link-kanji-words", help="Index dictionary entries by kanji literal"
    )
    link.add_argument("--db", default=None)
    link.set_defaults(func=cmd_link_kanji_words)

    practice = sub.add_parser(
        "import-jtest4you-n5", help="Import JLPT N5 tests from JTest4You"
    )
    practice.add_argument("--db", default=None)
    practice.add_argument("--limit", type=int, default=None)
    practice.set_defaults(func=cmd_import_jtest4you)

    tatoeba = sub.add_parser(
        "ingest-tatoeba", help="Import Tatoeba Japanese sentences"
    )
    tatoeba.add_argument("--db", default=None)
    tatoeba.add_argument(
        "--sentences",
        default=str(_ROOT / "data" / "tatoeba" / "jpn_sentences.tsv.bz2"),
    )
    tatoeba.add_argument(
        "--translations",
        default=str(_ROOT / "data" / "tatoeba" / "eng_sentences.tsv.bz2"),
    )
    tatoeba.add_argument(
        "--links",
        default=str(_ROOT / "data" / "tatoeba" / "jpn-eng_links.tsv.bz2"),
    )
    tatoeba.add_argument("--limit", type=int, default=5000)
    tatoeba.add_argument("--replace", action="store_true")
    tatoeba.set_defaults(func=cmd_ingest_tatoeba)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
