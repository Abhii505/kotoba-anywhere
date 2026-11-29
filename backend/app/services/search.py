"""Dictionary search across exact forms, prefixes, and FTS indexes."""

from __future__ import annotations

from sqlalchemy import select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, selectinload

from ..models import DictEntry, Sense
from ..schemas import EntryOut, FormOut, SenseOut
from .normalize import is_latin, normalize
from .romaji import romaji_to_hiragana

_MAX_CANDIDATES = 200


def _fts_prefix_query(query: str) -> str:
    tokens = [part for part in "".join(c if c.isalnum() else " " for c in query).split() if part]
    if not tokens:
        return ""
    return " AND ".join(f'"{token}"*' for token in tokens)


def _fts_trigram_query(query: str) -> str:
    escaped = query.replace('"', '""')
    return f'"{escaped}"'


def _form_candidates(
    db: Session, query: str, exact_rank: float, prefix_rank: float
) -> list[tuple[int, float]]:
    upper = query + "\uffff"
    rows = db.execute(
        text(
            """
            SELECT f.entry_id,
                   MIN(CASE WHEN f.normalized = :q OR f.reading_norm = :q THEN 0 ELSE 1 END) AS rank
            FROM entry_forms f
            JOIN dict_entries e ON e.id = f.entry_id
            WHERE f.normalized = :q OR f.reading_norm = :q
               OR (f.normalized >= :q AND f.normalized < :upper)
               OR (f.reading_norm >= :q AND f.reading_norm < :upper)
            GROUP BY f.entry_id
            ORDER BY rank, e.common_rank, f.entry_id
            LIMIT :cap
            """
        ),
        {"q": query, "upper": upper, "cap": _MAX_CANDIDATES},
    ).all()
    return [
        (int(entry_id), exact_rank if int(rank) == 0 else prefix_rank)
        for entry_id, rank in rows
    ]


def _candidate_scores(db: Session, normalized_query: str) -> dict[int, float]:
    scores: dict[int, float] = {}

    def add(entry_id: int, rank: float) -> None:
        current = scores.get(entry_id)
        if current is None or rank < current:
            scores[entry_id] = rank

    for entry_id, score in _form_candidates(db, normalized_query, 0.0, 1.0):
        add(entry_id, score)

    if is_latin(normalized_query) and len(normalized_query) >= 3:
        romaji_kana = romaji_to_hiragana(normalized_query)
        if romaji_kana:
            for entry_id, score in _form_candidates(db, romaji_kana, 0.5, 1.5):
                add(entry_id, score)

    if is_latin(normalized_query):
        exact_rows = db.execute(
            text(
                """
                SELECT s.entry_id, MIN(s.ord * 1000 + g.ord) AS pos
                FROM senses s
                JOIN glosses g ON g.sense_id = s.id
                JOIN dict_entries e ON e.id = s.entry_id
                WHERE lower(g.text) = :q
                GROUP BY s.entry_id
                ORDER BY pos, e.common_rank, s.entry_id
                LIMIT :cap
                """
            ),
            {"q": normalized_query, "cap": _MAX_CANDIDATES},
        ).all()
        for index, (entry_id, *_rest) in enumerate(exact_rows):
            add(int(entry_id), 2.0 + index / 100000)

        phrase = _fts_trigram_query(normalized_query)
        for base_rank, match in ((2.5, phrase), (3.0, _fts_prefix_query(normalized_query))):
            if not match:
                continue
            try:
                rows = db.execute(
                    text(
                        """
                        SELECT entry_id FROM gloss_fts
                        WHERE gloss_fts MATCH :match
                        ORDER BY rank
                        LIMIT :cap
                        """
                    ),
                    {"match": match, "cap": _MAX_CANDIDATES},
                ).all()
            except OperationalError:
                rows = []
            for index, (entry_id,) in enumerate(rows):
                add(int(entry_id), base_rank + index / 100000)
    elif len(normalized_query) >= 3:
        try:
            rows = db.execute(
                text(
                    """
                    SELECT entry_id FROM forms_fts
                    WHERE forms_fts MATCH :match
                    ORDER BY rank
                    LIMIT :cap
                    """
                ),
                {"match": _fts_trigram_query(normalized_query), "cap": _MAX_CANDIDATES},
            ).all()
        except OperationalError:
            rows = []
        for index, (entry_id,) in enumerate(rows):
            add(int(entry_id), 2.0 + index / 100000)

    return scores


def search_entries(
    db: Session, query: str, limit: int = 20, offset: int = 0
) -> tuple[str, list[DictEntry], int]:
    normalized_query = normalize(query)
    if not normalized_query:
        return normalized_query, [], 0

    scores = _candidate_scores(db, normalized_query)
    if not scores:
        return normalized_query, [], 0

    stmt = (
        select(DictEntry)
        .where(DictEntry.id.in_(list(scores)))
        .options(
            selectinload(DictEntry.forms),
            selectinload(DictEntry.senses).selectinload(Sense.glosses),
        )
    )
    entries = list(db.execute(stmt).scalars().all())
    entries.sort(key=lambda entry: (scores.get(entry.id, 9), entry.common_rank, entry.id))
    return normalized_query, entries[offset : offset + limit], len(entries)


def entry_to_out(entry: DictEntry) -> EntryOut:
    readings: list[str] = []
    for form in entry.forms:
        candidate = form.text if form.kind == "kana" else form.reading
        if candidate and candidate not in readings:
            readings.append(candidate)

    meanings: list[str] = []
    pos: list[str] = []
    senses_out: list[SenseOut] = []
    for sense in entry.senses:
        glosses = [gloss.text for gloss in sense.glosses]
        senses_out.append(
            SenseOut(
                pos=list(sense.pos or []),
                misc=list(sense.misc or []),
                xref=list(sense.xref or []),
                glosses=glosses,
            )
        )
        for gloss in glosses:
            if gloss not in meanings:
                meanings.append(gloss)
        for tag in sense.pos or []:
            if tag not in pos:
                pos.append(tag)

    return EntryOut(
        id=entry.id,
        source=entry.source,
        source_id=entry.source_id,
        is_common=entry.is_common,
        jlpt=entry.jlpt,
        forms=[FormOut.model_validate(form) for form in entry.forms],
        readings=readings,
        meanings=meanings,
        pos=pos,
        senses=senses_out,
    )
