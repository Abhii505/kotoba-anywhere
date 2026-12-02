"""Sentence laboratory endpoints backed by imported Tatoeba data."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..models import DictEntry, Sentence, SentenceLink, SentenceToken, Sense, VocabItem
from ..schemas import (
    SentenceDetailOut,
    SentenceEntryOut,
    SentenceExtractOut,
    SentenceExtractRequest,
    SentenceListOut,
    SentenceSummaryOut,
    SentenceTokenOut,
    SentenceTranslationOut,
)
from ..services.normalize import normalize
from ..services.tokenize import is_content_token

router = APIRouter(prefix="/sentences", tags=["sentences"])


def _translation_rows(
    db: Session, sentence_ids: list[int]
) -> list[tuple[int, Sentence]]:
    if not sentence_ids:
        return []
    rows = db.execute(
        select(SentenceLink.sentence_id, Sentence)
        .join(Sentence, SentenceLink.translation_id == Sentence.id)
        .where(
            SentenceLink.sentence_id.in_(sentence_ids),
            Sentence.lang == "eng",
        )
        .order_by(SentenceLink.sentence_id, Sentence.id)
    ).all()
    return [(int(sentence_id), translation) for sentence_id, translation in rows]


def _token_stats(
    db: Session, sentence_ids: list[int]
) -> dict[int, tuple[int, int]]:
    if not sentence_ids:
        return {}
    rows = db.execute(
        select(
            SentenceToken.sentence_id,
            func.count(SentenceToken.id),
            func.count(SentenceToken.entry_id),
        )
        .where(SentenceToken.sentence_id.in_(sentence_ids))
        .group_by(SentenceToken.sentence_id)
    ).all()
    return {int(row[0]): (int(row[1]), int(row[2])) for row in rows}


def _summary(
    sentence: Sentence,
    translation: str | None,
    token_count: int,
    linked_count: int,
) -> SentenceSummaryOut:
    return SentenceSummaryOut(
        id=sentence.id,
        text=sentence.text,
        lang=sentence.lang,
        license=sentence.license,
        translation=translation,
        token_count=token_count,
        linked_count=linked_count,
    )


def _entry_summary(entry: DictEntry) -> SentenceEntryOut:
    forms: list[str] = []
    readings: list[str] = []
    meanings: list[str] = []
    for form in entry.forms:
        if form.text not in forms:
            forms.append(form.text)
        if form.reading and form.reading not in readings:
            readings.append(form.reading)
    for sense in entry.senses:
        for gloss in sense.glosses:
            if gloss.text not in meanings:
                meanings.append(gloss.text)
    return SentenceEntryOut(
        id=entry.id,
        forms=forms[:4],
        readings=readings[:4],
        meanings=meanings[:4],
        jlpt=entry.jlpt,
        is_common=entry.is_common,
    )


@router.get("", response_model=SentenceListOut)
def list_sentences(
    q: str | None = Query(None, max_length=200),
    lang: str = Query("jpn", min_length=2, max_length=8),
    random: bool = False,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> SentenceListOut:
    query = q.strip() if q else None
    stmt = select(Sentence).where(Sentence.lang == lang)
    if query:
        pattern = f"%{query}%"
        translation_ids = (
            select(SentenceLink.sentence_id)
            .join(Sentence, SentenceLink.translation_id == Sentence.id)
            .where(Sentence.text.ilike(pattern))
        )
        token_ids = select(SentenceToken.sentence_id).where(
            or_(
                SentenceToken.surface.ilike(pattern),
                SentenceToken.lemma.ilike(pattern),
            )
        )
        stmt = stmt.where(
            or_(
                Sentence.text.ilike(pattern),
                Sentence.id.in_(translation_ids),
                Sentence.id.in_(token_ids),
            )
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    ordered = stmt.order_by(func.random()) if random else stmt.order_by(Sentence.id)
    sentences = db.execute(ordered.offset(offset).limit(limit)).scalars().all()
    sentence_ids = [sentence.id for sentence in sentences]
    translation_map: dict[int, list[str]] = {}
    for sentence_id, translation in _translation_rows(db, sentence_ids):
        translation_map.setdefault(sentence_id, []).append(translation.text)
    stats = _token_stats(db, sentence_ids)

    results = [
        _summary(
            sentence,
            (translation_map.get(sentence.id) or [None])[0],
            *stats.get(sentence.id, (0, 0)),
        )
        for sentence in sentences
    ]
    return SentenceListOut(query=query, total=total, results=results)


@router.get("/{sentence_id}", response_model=SentenceDetailOut)
def get_sentence(
    sentence_id: int, db: Session = Depends(get_db)
) -> SentenceDetailOut:
    sentence = db.get(Sentence, sentence_id)
    if sentence is None:
        raise HTTPException(status_code=404, detail="Sentence not found")

    tokens = db.execute(
        select(SentenceToken)
        .where(SentenceToken.sentence_id == sentence.id)
        .order_by(SentenceToken.ord)
    ).scalars().all()
    entry_ids = [token.entry_id for token in tokens if token.entry_id is not None]
    entries = (
        db.execute(
            select(DictEntry)
            .where(DictEntry.id.in_(entry_ids))
            .options(
                selectinload(DictEntry.forms),
                selectinload(DictEntry.senses).selectinload(Sense.glosses),
            )
        ).scalars().all()
        if entry_ids
        else []
    )
    entry_map = {entry.id: _entry_summary(entry) for entry in entries}
    translations = [
        SentenceTranslationOut(
            id=translation.id,
            text=translation.text,
            lang=translation.lang,
            license=translation.license,
        )
        for _, translation in _translation_rows(db, [sentence.id])
    ]

    return SentenceDetailOut(
        id=sentence.id,
        text=sentence.text,
        lang=sentence.lang,
        license=sentence.license,
        translation=translations[0].text if translations else None,
        token_count=len(tokens),
        linked_count=sum(1 for token in tokens if token.entry_id is not None),
        tokens=[
            SentenceTokenOut(
                ord=token.ord,
                surface=token.surface,
                lemma=token.lemma,
                reading=token.reading,
                pos=token.pos,
                entry_id=token.entry_id,
                entry=entry_map.get(token.entry_id) if token.entry_id else None,
            )
            for token in tokens
        ],
        translations=translations,
    )


@router.post("/{sentence_id}/extract", response_model=SentenceExtractOut)
def extract_vocab(
    sentence_id: int,
    payload: SentenceExtractRequest,
    db: Session = Depends(get_db),
) -> SentenceExtractOut:
    sentence = db.get(Sentence, sentence_id)
    if sentence is None:
        raise HTTPException(status_code=404, detail="Sentence not found")

    tokens = db.execute(
        select(SentenceToken)
        .where(SentenceToken.sentence_id == sentence.id)
        .order_by(SentenceToken.ord)
    ).scalars().all()

    added = 0
    existing = 0
    seen: set[str] = set()
    words: list[str] = []
    for token in tokens:
        if token.entry_id is None:
            continue
        if not payload.include_particles and not is_content_token({"pos": token.pos}):
            continue
        surface = token.lemma or token.surface
        normalized = normalize(surface)
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)

        item = db.execute(
            select(VocabItem)
            .where(
                or_(
                    VocabItem.normalized == normalized,
                    VocabItem.surface == surface,
                )
            )
            .limit(1)
        ).scalars().first()
        if item is not None:
            existing += 1
            continue

        db.add(
            VocabItem(
                surface=surface,
                normalized=normalized,
                entry_id=token.entry_id,
                state=payload.state,
            )
        )
        added += 1
        words.append(surface)

    db.commit()
    return SentenceExtractOut(
        added=added,
        existing=existing,
        total=added + existing,
        words=words,
    )
