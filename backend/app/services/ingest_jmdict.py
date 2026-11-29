"""Stream JMdict XML into SQLite and rebuild the FTS indexes."""

from __future__ import annotations

import gzip
import json
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

from lxml import etree

from .normalize import normalize

_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
_BATCH_SIZE = 5000


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _common_rank(kanji_elements: list, reading_elements: list) -> int:
    """Lower is more frequent. Based on EDRDG priority tags plus nfXX."""
    bases = {
        "ichi1": 0,
        "news1": 1000,
        "spec1": 2000,
        "gai1": 3000,
        "ichi2": 20000,
        "news2": 21000,
        "spec2": 22000,
        "gai2": 23000,
    }
    base = 999999
    nf = 999
    for element in [*kanji_elements, *reading_elements]:
        for node in [*element.findall("ke_pri"), *element.findall("re_pri")]:
            value = (node.text or "").strip()
            if not value:
                continue
            if value in bases:
                base = min(base, bases[value])
            elif value.startswith("nf") and value[2:].isdigit():
                nf = min(nf, int(value[2:]))
    if base < 999999:
        return base + (nf if nf < 999 else 99)
    if nf < 999:
        return 5000 + nf
    return 999999


def _flush(
    conn: sqlite3.Connection,
    entries: list[tuple],
    forms: list[tuple],
    senses: list[tuple],
    glosses: list[tuple],
) -> None:
    if entries:
        conn.executemany(
            "INSERT INTO dict_entries(id, source, source_id, is_common, common_rank, jlpt, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            entries,
        )
        entries.clear()
    if forms:
        conn.executemany(
            "INSERT INTO entry_forms(id, entry_id, text, reading, kind, is_primary, normalized, reading_norm) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            forms,
        )
        forms.clear()
    if senses:
        conn.executemany(
            "INSERT INTO senses(id, entry_id, ord, pos, misc, xref) VALUES (?, ?, ?, ?, ?, ?)",
            senses,
        )
        senses.clear()
    if glosses:
        conn.executemany(
            "INSERT INTO glosses(id, sense_id, ord, lang, text) VALUES (?, ?, ?, ?, ?)",
            glosses,
        )
        glosses.clear()
    conn.commit()


def rebuild_fts(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM forms_fts")
    conn.execute(
        """
        INSERT INTO forms_fts(entry_id, text, reading)
        SELECT entry_id, group_concat(text, ' '), group_concat(coalesce(reading, ''), ' ')
        FROM entry_forms
        GROUP BY entry_id
        """
    )
    conn.execute("DELETE FROM gloss_fts")
    conn.execute(
        """
        INSERT INTO gloss_fts(entry_id, text)
        SELECT s.entry_id, group_concat(g.text, ' ')
        FROM senses s
        JOIN glosses g ON g.sense_id = s.id
        GROUP BY s.entry_id
        """
    )
    conn.execute("INSERT INTO forms_fts(forms_fts) VALUES('optimize')")
    conn.execute("INSERT INTO gloss_fts(gloss_fts) VALUES('optimize')")
    conn.commit()


def ingest_jmdict(
    path: Path,
    db_path: Path,
    limit: int | None = None,
    replace: bool = False,
) -> dict[str, int | float]:
    if not path.exists():
        raise FileNotFoundError(f"JMdict file not found: {path}")
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database not found: {db_path}. Run `python -m app.cli init-db` first."
        )

    started = time.perf_counter()
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA synchronous=OFF")
        conn.execute("PRAGMA journal_mode=MEMORY")

        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        if "dict_entries" not in tables:
            raise RuntimeError("Schema missing. Run `python -m app.cli init-db` first.")

        existing = conn.execute("SELECT COUNT(*) FROM dict_entries").fetchone()[0]
        if existing and not replace:
            raise RuntimeError(
                f"dict_entries already has {existing} rows. Re-run with --replace to rebuild."
            )
        if replace:
            conn.execute("DELETE FROM dict_entries")
            conn.execute("DELETE FROM forms_fts")
            conn.execute("DELETE FROM gloss_fts")
            conn.commit()

        counts = {"entries": 0, "forms": 0, "senses": 0, "glosses": 0}
        entry_id = form_id = sense_id = gloss_id = 0
        entries_batch: list[tuple] = []
        forms_batch: list[tuple] = []
        senses_batch: list[tuple] = []
        glosses_batch: list[tuple] = []
        created_at = _now_iso()

        with gzip.open(path, "rb") as handle:
            context = etree.iterparse(
                handle,
                events=("end",),
                tag="entry",
                resolve_entities=True,
                huge_tree=True,
            )
            for _, element in context:
                ent_seq = element.findtext("ent_seq")
                if not ent_seq:
                    element.clear()
                    continue

                entry_id += 1
                kanji_elements = element.findall("k_ele")
                reading_elements = element.findall("r_ele")
                common_rank = _common_rank(kanji_elements, reading_elements)
                is_common = common_rank < 999999
                entries_batch.append(
                    (
                        entry_id,
                        "jmdict",
                        ent_seq,
                        1 if is_common else 0,
                        common_rank,
                        None,
                        created_at,
                    )
                )

                seen_forms: set[tuple[str, str]] = set()
                for index, kanji in enumerate(kanji_elements):
                    text_value = kanji.findtext("keb")
                    if not text_value or (text_value, "kanji") in seen_forms:
                        continue
                    seen_forms.add((text_value, "kanji"))
                    form_id += 1
                    forms_batch.append(
                        (
                            form_id,
                            entry_id,
                            text_value,
                            None,
                            "kanji",
                            1 if index == 0 else 0,
                            normalize(text_value),
                            None,
                        )
                    )
                for index, reading in enumerate(reading_elements):
                    text_value = reading.findtext("reb")
                    if not text_value or (text_value, "kana") in seen_forms:
                        continue
                    seen_forms.add((text_value, "kana"))
                    form_id += 1
                    normalized = normalize(text_value)
                    forms_batch.append(
                        (
                            form_id,
                            entry_id,
                            text_value,
                            text_value,
                            "kana",
                            1 if index == 0 else 0,
                            normalized,
                            normalized,
                        )
                    )

                for sense_index, sense in enumerate(element.findall("sense"), start=1):
                    sense_id += 1
                    pos = [node.text for node in sense.findall("pos") if node.text]
                    misc = [node.text for node in sense.findall("misc") if node.text]
                    xref = [node.text for node in sense.findall("xref") if node.text]
                    senses_batch.append(
                        (
                            sense_id,
                            entry_id,
                            sense_index,
                            json.dumps(pos, ensure_ascii=False),
                            json.dumps(misc, ensure_ascii=False),
                            json.dumps(xref, ensure_ascii=False),
                        )
                    )
                    for gloss_index, gloss in enumerate(
                        sense.findall("gloss"), start=1
                    ):
                        lang = gloss.get(_XML_LANG) or "eng"
                        if lang != "eng" or not gloss.text:
                            continue
                        gloss_id += 1
                        glosses_batch.append(
                            (gloss_id, sense_id, gloss_index, lang, gloss.text)
                        )

                counts["entries"] += 1
                counts["forms"] = form_id
                counts["senses"] = sense_id
                counts["glosses"] = gloss_id

                if len(entries_batch) >= _BATCH_SIZE:
                    _flush(conn, entries_batch, forms_batch, senses_batch, glosses_batch)

                element.clear()
                parent = element.getparent()
                while parent is not None and element.getprevious() is not None:
                    del parent[0]

                if limit is not None and counts["entries"] >= limit:
                    break

        _flush(conn, entries_batch, forms_batch, senses_batch, glosses_batch)
        rebuild_fts(conn)
        conn.execute("ANALYZE")
        conn.execute("PRAGMA journal_mode=WAL")
        conn.commit()
    finally:
        conn.close()

    elapsed = time.perf_counter() - started
    counts["seconds"] = round(elapsed, 2)
    return counts
