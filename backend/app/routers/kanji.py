"""Kanji HTTP endpoints backed by KANJIDIC2 and KanjiVG."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..models import DictEntry, Kanji, KanjiComponent, Sense, WordKanji
from ..schemas import EntryOut, KanjiComponentOut, KanjiOut
from ..services.search import entry_to_out

router = APIRouter(prefix="/kanji", tags=["kanji"])

_ROOT = Path(__file__).resolve().parents[2]
KANJIVG_DIR = Path(os.environ.get("KOTOBA_KANJIVG", _ROOT / "data" / "kanjivg"))


def _svg_path(literal: str) -> Path:
    return KANJIVG_DIR / f"{literal}.svg"


@router.get("/{literal}", response_model=KanjiOut)
def get_kanji(literal: str, db: Session = Depends(get_db)) -> KanjiOut:
    if len(literal) != 1:
        raise HTTPException(status_code=404, detail="Kanji not found")
    entry = db.get(Kanji, literal)
    if entry is None:
        raise HTTPException(status_code=404, detail="Kanji not found")

    components = db.execute(
        select(KanjiComponent)
        .where(KanjiComponent.kanji == literal)
        .order_by(KanjiComponent.id)
    ).scalars().all()

    return KanjiOut(
        literal=entry.literal,
        stroke_count=entry.stroke_count,
        grade=entry.grade,
        jlpt=entry.jlpt,
        frequency=entry.frequency,
        radical=entry.radical,
        skip=entry.skip,
        meanings=entry.meanings,
        on_readings=entry.on_readings,
        kun_readings=entry.kun_readings,
        nanori=entry.nanori,
        components=[
            KanjiComponentOut(component=item.component, kind=item.kind)
            for item in components
        ],
        has_svg=_svg_path(literal).exists(),
    )


@router.get("/{literal}/words", response_model=list[EntryOut])
def kanji_words(
    literal: str,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[EntryOut]:
    if len(literal) != 1 or db.get(Kanji, literal) is None:
        raise HTTPException(status_code=404, detail="Kanji not found")

    stmt = (
        select(DictEntry)
        .join(WordKanji, WordKanji.entry_id == DictEntry.id)
        .where(WordKanji.literal == literal)
        .options(
            selectinload(DictEntry.forms),
            selectinload(DictEntry.senses).selectinload(Sense.glosses),
        )
        .order_by(DictEntry.common_rank, DictEntry.id)
        .limit(limit)
    )
    entries = db.execute(stmt).scalars().unique().all()
    return [entry_to_out(entry) for entry in entries]


@router.get("/{literal}/svg")
def kanji_svg(literal: str) -> FileResponse:
    if len(literal) != 1:
        raise HTTPException(status_code=404, detail="Kanji not found")
    path = _svg_path(literal)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Stroke diagram not found")
    return FileResponse(
        path,
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=86400"},
    )
