"""Tests for applying OpenJLPT vocabulary levels."""

from __future__ import annotations

import json

from sqlalchemy import select

from app.models import DictEntry
from app.services.ingest_jlpt import ingest_jlpt


def _write(directory, name: str, rows: list[dict]) -> None:
    (directory / name).write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")


def _entry(db, source_id: str) -> DictEntry:
    return db.execute(
        select(DictEntry).where(DictEntry.source_id == source_id)
    ).scalar_one()


def test_ingest_jlpt_labels_entries(tmp_path, seeded):
    _write(
        tmp_path,
        "n5.json",
        [
            {"word": "食べる", "reading": "たべる", "level": "N5", "jmdict_id": 1000000},
        ],
    )
    _write(
        tmp_path,
        "n4.json",
        [
            {"word": "猫", "reading": "ねこ", "level": "N4", "jmdict_id": 1000010},
            {"word": "missing", "reading": "missing", "level": "N4", "jmdict_id": 9999999},
        ],
    )

    result = ingest_jlpt(seeded, tmp_path)

    assert result["assigned"] == 2
    assert result["missing"] == 1
    assert result["skipped"] == 0
    assert result["N5"] == 1
    assert result["N4"] == 1
    assert _entry(seeded, "1000000").jlpt == "N5"
    assert _entry(seeded, "1000010").jlpt == "N4"


def test_ingest_jlpt_uses_easiest_duplicate_level(tmp_path, seeded):
    _write(
        tmp_path,
        "n2.json",
        [
            {"word": "食べる", "reading": "たべる", "level": "N2", "jmdict_id": 1000000},
        ],
    )
    _write(
        tmp_path,
        "n5.json",
        [
            {"word": "食べる", "reading": "たべる", "level": "N5", "jmdict_id": 1000000},
        ],
    )

    result = ingest_jlpt(seeded, tmp_path)

    assert result["assigned"] == 1
    assert result["N5"] == 1
    assert result["N2"] == 0
    assert _entry(seeded, "1000000").jlpt == "N5"


def test_ingest_jlpt_replace_clears_stale_levels(tmp_path, seeded):
    taberu = _entry(seeded, "1000000")
    taberu.jlpt = "N1"
    seeded.commit()
    _write(
        tmp_path,
        "n5.json",
        [
            {"word": "食べる", "reading": "たべる", "level": "N5", "jmdict_id": 1000000},
        ],
    )

    result = ingest_jlpt(seeded, tmp_path, replace=True)

    assert result["assigned"] == 1
    assert _entry(seeded, "1000000").jlpt == "N5"
    assert _entry(seeded, "1000010").jlpt is None
