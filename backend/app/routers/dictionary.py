"""Dictionary HTTP endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..models import DictEntry, Sense
from ..schemas import EntryOut, SearchResponse
from ..services.search import entry_to_out, search_entries

router = APIRouter(prefix="/dict", tags=["dictionary"])


@router.get("/search", response_model=SearchResponse)
def search(
    q: str = Query(..., min_length=1, max_length=128),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> SearchResponse:
    normalized, entries, total = search_entries(db, q, limit=limit, offset=offset)
    return SearchResponse(
        query=q,
        normalized=normalized,
        total=total,
        results=[entry_to_out(entry) for entry in entries],
    )


@router.get("/entries/{entry_id}", response_model=EntryOut)
def get_entry(entry_id: int, db: Session = Depends(get_db)) -> EntryOut:
    stmt = (
        select(DictEntry)
        .where(DictEntry.id == entry_id)
        .options(
            selectinload(DictEntry.forms),
            selectinload(DictEntry.senses).selectinload(Sense.glosses),
        )
    )
    entry = db.execute(stmt).scalar_one_or_none()
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    return entry_to_out(entry)
