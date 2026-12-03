"""Apply OpenJLPT N5-N1 vocabulary levels to JMdict entries.

OpenJLPT is a cleaned, community-maintained snapshot of Jonathan Waller's
JLPT lists. Levels are approximate: the Japan Foundation does not publish
official vocabulary lists for the post-2010 JLPT.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ..models import DictEntry

LEVELS = ("N5", "N4", "N3", "N2", "N1")
_LEVEL_RANK = {level: index for index, level in enumerate(LEVELS)}
_LEVEL_FILES = {level.lower(): level for level in LEVELS}


def _iter_files(directory: Path) -> Iterator[tuple[str, Path]]:
    for stem, level in _LEVEL_FILES.items():
        path = directory / f"{stem}.json"
        if path.exists():
            yield level, path


def ingest_jlpt(
    db: Session,
    directory: Path,
    *,
    replace: bool = False,
) -> dict[str, int]:
    if not directory.exists():
        raise FileNotFoundError(f"OpenJLPT directory not found: {directory}")

    files = list(_iter_files(directory))
    if not files:
        raise FileNotFoundError(
            f"No n5.json-n1.json files found in {directory}"
        )

    if replace:
        db.execute(update(DictEntry).values(jlpt=None))

    assigned = 0
    unchanged = 0
    missing = 0
    skipped = 0
    by_level: dict[str, int] = {level: 0 for level in LEVELS}
    chosen: dict[str, str] = {}

    for level, path in files:
        rows = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(rows, list):
            raise ValueError(f"Expected a list in {path}")
        for row in rows:
            jmdict_id = row.get("jmdict_id") if isinstance(row, dict) else None
            if jmdict_id is None:
                skipped += 1
                continue
            source_id = str(jmdict_id)
            current = chosen.get(source_id)
            if current is None or _LEVEL_RANK[level] < _LEVEL_RANK[current]:
                chosen[source_id] = level

    for source_id, level in chosen.items():
        entry = db.execute(
            select(DictEntry).where(
                DictEntry.source == "jmdict",
                DictEntry.source_id == source_id,
            )
        ).scalar_one_or_none()
        if entry is None:
            missing += 1
            continue
        by_level[level] += 1
        if entry.jlpt == level:
            unchanged += 1
            continue
        entry.jlpt = level
        assigned += 1

    db.commit()
    return {
        "assigned": assigned,
        "unchanged": unchanged,
        "missing": missing,
        "skipped": skipped,
        **{level: count for level, count in by_level.items()},
    }
