"""Ingest KANJIDIC2 and KanjiVG data into SQLite."""

from __future__ import annotations

import gzip
import json
import re
import sqlite3
import time
import zipfile
from pathlib import Path
from typing import Any

from lxml import etree

_SVG_FILE = re.compile(r"^kanji/([0-9a-f]{5})\.svg$")
_BATCH_SIZE = 5000


def _is_kanji(codepoint: int) -> bool:
    return (
        0x3400 <= codepoint <= 0x4DBF
        or 0x4E00 <= codepoint <= 0x9FFF
        or 0xF900 <= codepoint <= 0xFAFF
        or 0x20000 <= codepoint <= 0x2FA1F
    )


def _kvg_attr(element: etree._Element, name: str) -> str | None:
    for key, value in element.attrib.items():
        if key == name or key.endswith("}" + name):
            return value
    return None


def parse_kanjidic2(
    path: Path, limit: int | None = None
) -> list[dict[str, Any]]:
    """Parse KANJIDIC2 into plain dicts without touching the database."""
    rows: list[dict[str, Any]] = []
    with gzip.open(path, "rb") as handle:
        context = etree.iterparse(
            handle,
            events=("end",),
            tag="character",
            resolve_entities=True,
            huge_tree=True,
        )
        for _, element in context:
            literal = element.findtext("literal")
            if not literal:
                element.clear()
                continue

            misc = element.find("misc")
            stroke_count = None
            grade = None
            frequency = None
            jlpt = None
            if misc is not None:
                raw_strokes = misc.findtext("stroke_count")
                stroke_count = int(raw_strokes) if raw_strokes else None
                raw_grade = misc.findtext("grade")
                grade = int(raw_grade) if raw_grade else None
                raw_freq = misc.findtext("freq")
                frequency = int(raw_freq) if raw_freq else None
                jlpt = misc.findtext("jlpt")

            skip = None
            query_code = element.find("query_code")
            if query_code is not None:
                for code in query_code.findall("q_code"):
                    if code.get("qc_type") == "skip":
                        skip = (code.text or "").strip() or None
                        break

            on_readings: list[str] = []
            kun_readings: list[str] = []
            nanori: list[str] = []
            meanings: list[str] = []
            reading_meaning = element.find("reading_meaning")
            if reading_meaning is not None:
                for group in reading_meaning.findall("rmgroup"):
                    for reading in group.findall("reading"):
                        text = (reading.text or "").strip()
                        if not text:
                            continue
                        kind = reading.get("r_type")
                        if kind == "ja_on" and text not in on_readings:
                            on_readings.append(text)
                        elif kind == "ja_kun" and text not in kun_readings:
                            kun_readings.append(text)
                        elif kind == "nanori" and text not in nanori:
                            nanori.append(text)
                    for meaning in group.findall("meaning"):
                        lang = meaning.get("m_lang")
                        text = (meaning.text or "").strip()
                        if text and lang in (None, "en") and text not in meanings:
                            meanings.append(text)

            rows.append(
                {
                    "literal": literal,
                    "stroke_count": stroke_count,
                    "grade": grade,
                    "jlpt": jlpt,
                    "frequency": frequency,
                    "skip": skip,
                    "meanings": meanings,
                    "on_readings": on_readings,
                    "kun_readings": kun_readings,
                    "nanori": nanori,
                }
            )

            element.clear()
            parent = element.getparent()
            while parent is not None and element.getprevious() is not None:
                del parent[0]

            if limit is not None and len(rows) >= limit:
                break
    return rows


def parse_kanjivg_svg(data: bytes, literal: str) -> tuple[list[tuple[str, str]], str | None]:
    """Return (components, radical) for one KanjiVG SVG."""
    root = etree.fromstring(data)
    components: list[tuple[str, str]] = []
    seen: set[str] = set()
    radical: str | None = None

    for element in root.iter():
        if not isinstance(element.tag, str):
            continue
        component = _kvg_attr(element, "element")
        if not component:
            continue
        if component == literal:
            if radical is None and _kvg_attr(element, "radical"):
                radical = literal
            continue
        if component in seen:
            continue
        kind = "radical" if _kvg_attr(element, "radical") else "part"
        components.append((component, kind))
        seen.add(component)
        if kind == "radical" and radical is None:
            radical = component

        original = _kvg_attr(element, "original")
        if original and original != literal and original not in seen:
            components.append((original, "original"))
            seen.add(original)

    return components, radical


def ingest_kanjidic(
    path: Path,
    db_path: Path,
    limit: int | None = None,
    replace: bool = False,
) -> dict[str, int | float]:
    if not path.exists():
        raise FileNotFoundError(f"KANJIDIC2 file not found: {path}")
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database not found: {db_path}. Run `python -m app.cli init-db` first."
        )

    rows = parse_kanjidic2(path, limit=limit)
    started = time.perf_counter()
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA synchronous=OFF")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        if "kanji" not in tables:
            raise RuntimeError("Schema missing. Run `python -m app.cli init-db` first.")

        existing = conn.execute("SELECT COUNT(*) FROM kanji").fetchone()[0]
        if existing and not replace:
            raise RuntimeError(
                f"kanji already has {existing} rows. Re-run with --replace to rebuild."
            )
        if replace:
            conn.execute("DELETE FROM kanji")
            conn.commit()

        batch = [
            (
                row["literal"],
                row["stroke_count"],
                row["grade"],
                row["jlpt"],
                row["frequency"],
                None,
                row["skip"],
                json.dumps(row["meanings"], ensure_ascii=False),
                json.dumps(row["on_readings"], ensure_ascii=False),
                json.dumps(row["kun_readings"], ensure_ascii=False),
                json.dumps(row["nanori"], ensure_ascii=False),
            )
            for row in rows
        ]
        conn.executemany(
            "INSERT OR REPLACE INTO kanji("
            "literal, stroke_count, grade, jlpt, frequency, radical, skip, "
            "meanings, on_readings, kun_readings, nanori"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            batch,
        )
        conn.commit()
    finally:
        conn.close()

    return {
        "kanji": len(rows),
        "with_meanings": sum(1 for row in rows if row["meanings"]),
        "with_readings": sum(1 for row in rows if row["on_readings"] or row["kun_readings"]),
        "seconds": round(time.perf_counter() - started, 2),
    }


def ingest_kanjivg(
    path: Path,
    db_path: Path,
    output_dir: Path,
    limit: int | None = None,
    replace: bool = False,
) -> dict[str, int | float]:
    if not path.exists():
        raise FileNotFoundError(f"KanjiVG archive not found: {path}")
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database not found: {db_path}. Run `python -m app.cli init-db` first."
        )

    started = time.perf_counter()
    output_dir.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    extracted = 0
    skipped = 0
    components = 0
    radicals = 0
    missing = 0
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA synchronous=OFF")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        if "kanji" not in tables or "kanji_components" not in tables:
            raise RuntimeError("Schema missing. Run `python -m app.cli init-db` first.")

        if replace:
            conn.execute("DELETE FROM kanji_components")
            conn.commit()

        kanji_set = {row[0] for row in conn.execute("SELECT literal FROM kanji")}
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                match = _SVG_FILE.match(name)
                if not match:
                    continue
                codepoint = int(match.group(1), 16)
                if not _is_kanji(codepoint):
                    skipped += 1
                    continue
                literal = chr(codepoint)
                data = archive.read(name)
                (output_dir / f"{literal}.svg").write_bytes(data)
                extracted += 1

                if literal not in kanji_set:
                    missing += 1
                    continue

                parts, radical = parse_kanjivg_svg(data, literal)
                if parts:
                    conn.executemany(
                        "INSERT OR IGNORE INTO kanji_components(kanji, component, kind) "
                        "VALUES (?, ?, ?)",
                        [(literal, component, kind) for component, kind in parts],
                    )
                    components += len(parts)
                if radical:
                    conn.execute(
                        "UPDATE kanji SET radical = ? WHERE literal = ?",
                        (radical, literal),
                    )
                    radicals += 1
                conn.commit()

                if limit is not None and extracted >= limit:
                    break
    finally:
        conn.close()

    return {
        "svgs": extracted,
        "skipped_non_kanji": skipped,
        "components": components,
        "with_radical": radicals,
        "missing_kanji": missing,
        "seconds": round(time.perf_counter() - started, 2),
    }


def link_kanji_words(db_path: Path) -> dict[str, int | float]:
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    started = time.perf_counter()
    conn = sqlite3.connect(str(db_path))
    linked = 0
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA synchronous=OFF")
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        if "kanji" not in tables or "word_kanji" not in tables:
            raise RuntimeError("Schema missing. Run `python -m app.cli init-db` first.")

        before = conn.execute("SELECT COUNT(*) FROM word_kanji").fetchone()[0]
        kanji_set = {row[0] for row in conn.execute("SELECT literal FROM kanji")}
        batch: list[tuple[int, str, int]] = []
        cursor = conn.execute(
            "SELECT entry_id, text FROM entry_forms WHERE kind = 'kanji'"
        )
        for entry_id, text in cursor:
            for position, char in enumerate(text):
                if char in kanji_set:
                    batch.append((entry_id, char, position))
            if len(batch) >= _BATCH_SIZE:
                conn.executemany(
                    "INSERT OR IGNORE INTO word_kanji(entry_id, literal, position) "
                    "VALUES (?, ?, ?)",
                    batch,
                )
                batch.clear()
        if batch:
            conn.executemany(
                "INSERT OR IGNORE INTO word_kanji(entry_id, literal, position) "
                "VALUES (?, ?, ?)",
                batch,
            )
        conn.commit()
        after = conn.execute("SELECT COUNT(*) FROM word_kanji").fetchone()[0]
        linked = after - before
    finally:
        conn.close()

    return {
        "linked": linked,
        "seconds": round(time.perf_counter() - started, 2),
    }
