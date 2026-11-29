"""Shared pytest fixtures: a temporary SQLite database and seeded entries."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import DictEntry, EntryForm, Gloss, Sense  # noqa: E402
from app.services.ingest_jmdict import rebuild_fts  # noqa: E402
from app.services.normalize import normalize  # noqa: E402


@pytest.fixture()
def engine(tmp_path):
    db_path = tmp_path / "test.db"
    eng = create_engine(
        "sqlite:///" + db_path.as_posix(),
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(eng)
    with eng.begin() as connection:
        connection.exec_driver_sql(
            "CREATE VIRTUAL TABLE forms_fts USING fts5("
            "entry_id UNINDEXED, text, reading, tokenize='trigram')"
        )
        connection.exec_driver_sql(
            "CREATE VIRTUAL TABLE gloss_fts USING fts5("
            "entry_id UNINDEXED, text, tokenize='unicode61')"
        )
    yield eng
    eng.dispose()


@pytest.fixture()
def session(engine):
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    db: Session = factory()
    try:
        yield db
    finally:
        db.close()


def _add_entry(
    db: Session,
    source_id: str,
    kanji: str,
    reading: str,
    glosses: list[str],
    pos: list[str],
) -> DictEntry:
    entry = DictEntry(source="jmdict", source_id=source_id, is_common=True)
    db.add(entry)
    db.flush()

    db.add(
        EntryForm(
            entry_id=entry.id,
            text=kanji,
            reading=None,
            kind="kanji",
            is_primary=True,
            normalized=normalize(kanji),
            reading_norm=None,
        )
    )
    db.add(
        EntryForm(
            entry_id=entry.id,
            text=reading,
            reading=reading,
            kind="kana",
            is_primary=True,
            normalized=normalize(reading),
            reading_norm=normalize(reading),
        )
    )
    sense = Sense(entry_id=entry.id, ord=1, pos=pos, misc=[], xref=[])
    db.add(sense)
    db.flush()
    for index, text in enumerate(glosses, start=1):
        db.add(Gloss(sense_id=sense.id, ord=index, lang="eng", text=text))
    return entry


@pytest.fixture()
def seeded(session):
    _add_entry(session, "1000000", "食べる", "たべる", ["to eat"], ["Ichidan verb"])
    _add_entry(
        session,
        "1000010",
        "猫",
        "ねこ",
        ["cat"],
        ["noun (common) (futsuumeishi)"],
    )
    _add_entry(
        session,
        "1000020",
        "日本語",
        "にほんご",
        ["Japanese language"],
        ["noun (common) (futsuumeishi)"],
    )
    _add_entry(
        session,
        "1000030",
        "日本語学校",
        "にほんごがっこう",
        ["Japanese language school"],
        ["noun (common) (futsuumeishi)"],
    )
    _add_entry(
        session,
        "1000040",
        "食物",
        "しょくもつ",
        ["food"],
        ["noun (common) (futsuumeishi)"],
    )
    session.commit()

    raw = session.get_bind().raw_connection()
    try:
        rebuild_fts(raw)
    finally:
        raw.close()
    return session


@pytest.fixture()
def client(engine, session):
    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
