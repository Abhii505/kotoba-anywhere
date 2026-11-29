"""Vocabulary endpoints, including legacy localStorage import/export."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import VocabItem
from ..schemas import (
    LegacyImportRequest,
    LegacyImportResponse,
    VocabExport,
    VocabItemOut,
    VocabUpdateRequest,
)
from ..services.normalize import normalize

router = APIRouter(prefix="/vocab", tags=["vocabulary"])

_VALID_STATES = {"new", "seen", "known"}


def _find_entry_id(db: Session, normalized: str) -> int | None:
    row = db.execute(
        text(
            """
            SELECT f.entry_id
            FROM entry_forms f
            JOIN dict_entries e ON e.id = f.entry_id
            WHERE f.normalized = :value OR f.reading_norm = :value
            ORDER BY (f.normalized = :value) DESC, e.is_common DESC, e.id
            LIMIT 1
            """
        ),
        {"value": normalized},
    ).first()
    return int(row[0]) if row is not None else None


@router.post("/import/legacy", response_model=LegacyImportResponse)
def import_legacy(
    payload: LegacyImportRequest, db: Session = Depends(get_db)
) -> LegacyImportResponse:
    surfaces = sorted(set(payload.vocabStatuses) | set(payload.dictCache))
    imported = linked = unlinked = skipped = 0

    for surface in surfaces:
        status = payload.vocabStatuses.get(surface)
        if status is not None and status not in _VALID_STATES:
            skipped += 1
            status = None

        normalized = normalize(surface)
        if not normalized:
            skipped += 1
            continue

        item = db.execute(
            select(VocabItem).where(VocabItem.legacy_key == surface)
        ).scalar_one_or_none()
        if item is None:
            item = VocabItem(
                surface=surface,
                normalized=normalized,
                legacy_key=surface,
                state="new",
            )
            db.add(item)

        if status is not None:
            item.state = status

        if item.entry_id is None:
            entry_id = _find_entry_id(db, normalized)
            if entry_id is not None:
                item.entry_id = entry_id

        cached = payload.dictCache.get(surface)
        if cached is not None:
            item.legacy_cache_json = cached

        imported += 1
        if item.entry_id is not None:
            linked += 1
        else:
            unlinked += 1

    db.commit()
    return LegacyImportResponse(
        imported=imported, linked=linked, unlinked=unlinked, skipped=skipped
    )


@router.get("", response_model=list[VocabItemOut])
def list_vocab(db: Session = Depends(get_db)) -> list[VocabItemOut]:
    items = db.execute(select(VocabItem).order_by(VocabItem.id)).scalars().all()
    return [VocabItemOut.model_validate(item) for item in items]


@router.get("/export", response_model=VocabExport)
def export_vocab(db: Session = Depends(get_db)) -> VocabExport:
    items = db.execute(select(VocabItem).order_by(VocabItem.id)).scalars().all()
    return VocabExport(
        exportedAt=datetime.now(timezone.utc),
        items=[VocabItemOut.model_validate(item) for item in items],
    )


@router.patch("/{item_id}", response_model=VocabItemOut)
def update_vocab(
    item_id: int, payload: VocabUpdateRequest, db: Session = Depends(get_db)
) -> VocabItemOut:
    item = db.get(VocabItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Vocab item not found")
    if payload.state is not None:
        if payload.state not in _VALID_STATES:
            raise HTTPException(status_code=422, detail="Invalid state")
        item.state = payload.state
    if payload.notes is not None:
        item.notes = payload.notes
    if payload.favorite is not None:
        item.favorite = payload.favorite
    db.commit()
    db.refresh(item)
    return VocabItemOut.model_validate(item)
