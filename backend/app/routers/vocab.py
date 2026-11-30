"""Vocabulary endpoints, including legacy localStorage import/export."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import or_, select, text
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Collection, Tag, VocabItem
from ..schemas import (
    LegacyImportRequest,
    LegacyImportResponse,
    CollectionOut,
    VocabCreateRequest,
    VocabExport,
    VocabExportItem,
    VocabImportRequest,
    VocabImportResponse,
    VocabItemOut,
    VocabUpdateRequest,
)
from ..services.normalize import normalize
from ..services.vocab import get_or_create_collection, get_or_create_tag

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


def _validate_state(state: str) -> None:
    if state not in _VALID_STATES:
        raise HTTPException(status_code=422, detail="Invalid state")


def _find_item(db: Session, surface: str) -> VocabItem | None:
    return (
        db.execute(
            select(VocabItem)
            .where(or_(VocabItem.surface == surface, VocabItem.legacy_key == surface))
            .order_by(VocabItem.id)
            .limit(1)
        )
        .scalars()
        .first()
    )


def _resolve_collections(db: Session, ids: list[int]) -> list[Collection]:
    unique_ids = list(dict.fromkeys(ids))
    if not unique_ids:
        return []
    collections = (
        db.execute(select(Collection).where(Collection.id.in_(unique_ids)))
        .scalars()
        .all()
    )
    if len(collections) != len(unique_ids):
        raise HTTPException(status_code=404, detail="Collection not found")
    return collections


def _resolve_tags(db: Session, names: list[str]) -> list[Tag]:
    tags: list[Tag] = []
    seen: set[int] = set()
    for name in names:
        tag = get_or_create_tag(db, name)
        if tag is not None and tag.id not in seen:
            tags.append(tag)
            seen.add(tag.id)
    return tags


def _resolve_collection_names(db: Session, names: list[str]) -> list[Collection]:
    collections: list[Collection] = []
    seen: set[int] = set()
    for name in names:
        if not name.strip():
            continue
        collection = get_or_create_collection(db, name)
        if collection.id not in seen:
            collections.append(collection)
            seen.add(collection.id)
    return collections


def _apply_create(
    db: Session, item: VocabItem, payload: VocabCreateRequest
) -> VocabItem:
    fields = payload.model_fields_set
    if "state" in fields:
        _validate_state(payload.state)
        item.state = payload.state
    if "notes" in fields:
        item.notes = payload.notes
    if "favorite" in fields:
        item.favorite = payload.favorite
    if "collection_ids" in fields:
        item.collections = _resolve_collections(db, payload.collection_ids)
    if "tags" in fields:
        item.tags = _resolve_tags(db, payload.tags)
    if "entry_id" in fields:
        item.entry_id = payload.entry_id
    elif item.entry_id is None:
        item.entry_id = _find_entry_id(db, item.normalized)
    return item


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

        item = _find_item(db, surface)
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


@router.post("/import", response_model=VocabImportResponse)
def import_vocab(
    payload: VocabImportRequest, db: Session = Depends(get_db)
) -> VocabImportResponse:
    if payload.version not in {2, 3}:
        raise HTTPException(status_code=422, detail="Unsupported export version")

    imported = created = updated = skipped = 0
    tag_names: set[str] = set()

    try:
        for collection in payload.collections:
            get_or_create_collection(db, collection.name, collection.color)

        for entry in payload.items:
            surface = entry.surface.strip()
            normalized = normalize(surface)
            if not normalized:
                skipped += 1
                continue
            _validate_state(entry.state)

            item = _find_item(db, surface)
            if item is None:
                item = VocabItem(
                    surface=surface,
                    normalized=normalized,
                    legacy_key=surface,
                    state=entry.state,
                )
                db.add(item)
                created += 1
            else:
                item.surface = surface
                item.normalized = normalized
                item.state = entry.state
                updated += 1

            item.notes = entry.notes
            item.favorite = entry.favorite
            if entry.entry_id is not None:
                item.entry_id = entry.entry_id
            elif item.entry_id is None:
                item.entry_id = _find_entry_id(db, normalized)

            item.collections = _resolve_collection_names(db, entry.collections)
            item.tags = _resolve_tags(db, entry.tags)
            tag_names.update(name.strip().lower() for name in entry.tags if name.strip())
            imported += 1

        db.commit()
    except HTTPException:
        db.rollback()
        raise

    return VocabImportResponse(
        imported=imported,
        created=created,
        updated=updated,
        skipped=skipped,
        collections=len(payload.collections),
        tags=len(tag_names),
    )


@router.get("/export", response_model=VocabExport)
def export_vocab(db: Session = Depends(get_db)) -> VocabExport:
    items = db.execute(select(VocabItem).order_by(VocabItem.id)).scalars().all()
    collections = db.execute(select(Collection).order_by(Collection.name)).scalars().all()
    return VocabExport(
        exportedAt=datetime.now(timezone.utc),
        collections=[CollectionOut.model_validate(collection) for collection in collections],
        items=[
            VocabExportItem(
                surface=item.surface,
                normalized=item.normalized,
                entry_id=item.entry_id,
                state=item.state,
                notes=item.notes,
                favorite=item.favorite,
                collections=[collection.name for collection in item.collections],
                tags=[tag.name for tag in item.tags],
            )
            for item in items
        ],
    )


@router.delete("", status_code=204)
def reset_vocab(db: Session = Depends(get_db)) -> Response:
    items = db.execute(select(VocabItem)).scalars().all()
    for item in items:
        db.delete(item)
    db.commit()
    return Response(status_code=204)


@router.get("", response_model=list[VocabItemOut])
def list_vocab(
    state: str | None = None,
    favorite: bool | None = None,
    collection_id: int | None = None,
    tag: str | None = None,
    q: str | None = None,
    limit: int = Query(100, ge=1, le=5000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[VocabItemOut]:
    if state is not None:
        _validate_state(state)

    stmt = select(VocabItem)
    if state is not None:
        stmt = stmt.where(VocabItem.state == state)
    if favorite is not None:
        stmt = stmt.where(VocabItem.favorite.is_(favorite))
    if collection_id is not None:
        stmt = stmt.where(
            VocabItem.collections.any(Collection.id == collection_id)
        )
    if tag is not None:
        stmt = stmt.where(VocabItem.tags.any(Tag.name == tag))
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                VocabItem.surface.like(pattern),
                VocabItem.normalized.like(pattern),
                VocabItem.notes.like(pattern),
            )
        )

    stmt = (
        stmt.order_by(
            VocabItem.favorite.desc(),
            VocabItem.updated_at.desc(),
            VocabItem.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )
    items = db.execute(stmt).scalars().unique().all()
    return [VocabItemOut.model_validate(item) for item in items]


@router.post("", response_model=VocabItemOut)
def create_vocab(
    payload: VocabCreateRequest, db: Session = Depends(get_db)
) -> VocabItemOut:
    surface = payload.surface.strip()
    normalized = normalize(surface)
    if not normalized:
        raise HTTPException(status_code=422, detail="Invalid surface")

    try:
        item = _find_item(db, surface)
        if item is None:
            item = VocabItem(
                surface=surface,
                normalized=normalized,
                legacy_key=surface,
                state="new",
            )
            db.add(item)
            _apply_create(db, item, payload)
        else:
            item.surface = surface
            item.normalized = normalized
            if item.legacy_key is None:
                item.legacy_key = surface
            _apply_create(db, item, payload)

        db.commit()
        db.refresh(item)
    except HTTPException:
        db.rollback()
        raise
    return VocabItemOut.model_validate(item)


@router.get("/{item_id}", response_model=VocabItemOut)
def get_vocab(item_id: int, db: Session = Depends(get_db)) -> VocabItemOut:
    item = db.get(VocabItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Vocab item not found")
    return VocabItemOut.model_validate(item)


@router.patch("/{item_id}", response_model=VocabItemOut)
def update_vocab(
    item_id: int, payload: VocabUpdateRequest, db: Session = Depends(get_db)
) -> VocabItemOut:
    item = db.get(VocabItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Vocab item not found")
    if payload.state is not None:
        _validate_state(payload.state)
        item.state = payload.state
    if payload.notes is not None:
        item.notes = payload.notes
    if payload.favorite is not None:
        item.favorite = payload.favorite
    try:
        if payload.collection_ids is not None:
            item.collections = _resolve_collections(db, payload.collection_ids)
        if payload.tags is not None:
            item.tags = _resolve_tags(db, payload.tags)
        db.commit()
        db.refresh(item)
    except HTTPException:
        db.rollback()
        raise
    return VocabItemOut.model_validate(item)


@router.delete("/{item_id}", status_code=204)
def delete_vocab(item_id: int, db: Session = Depends(get_db)) -> Response:
    item = db.get(VocabItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Vocab item not found")
    db.delete(item)
    db.commit()
    return Response(status_code=204)
