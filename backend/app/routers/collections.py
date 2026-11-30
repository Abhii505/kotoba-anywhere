"""Vocabulary collection endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Collection, VocabCollection
from ..schemas import CollectionCreate, CollectionOut, CollectionUpdate

router = APIRouter(prefix="/collections", tags=["collections"])


def _duplicate_name(db: Session, name: str, exclude_id: int | None = None) -> bool:
    stmt = select(Collection.id).where(func.lower(Collection.name) == name.lower())
    if exclude_id is not None:
        stmt = stmt.where(Collection.id != exclude_id)
    return db.execute(stmt).first() is not None


@router.get("", response_model=list[CollectionOut])
def list_collections(db: Session = Depends(get_db)) -> list[CollectionOut]:
    collections = db.execute(select(Collection).order_by(Collection.name)).scalars().all()
    return [CollectionOut.model_validate(collection) for collection in collections]


@router.post("", response_model=CollectionOut)
def create_collection(
    payload: CollectionCreate, db: Session = Depends(get_db)
) -> CollectionOut:
    name = payload.name.strip()
    if _duplicate_name(db, name):
        raise HTTPException(status_code=409, detail="Collection already exists")
    collection = Collection(name=name, color=payload.color)
    db.add(collection)
    db.commit()
    db.refresh(collection)
    return CollectionOut.model_validate(collection)


@router.patch("/{collection_id}", response_model=CollectionOut)
def update_collection(
    collection_id: int, payload: CollectionUpdate, db: Session = Depends(get_db)
) -> CollectionOut:
    collection = db.get(Collection, collection_id)
    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found")

    fields = payload.model_fields_set
    if "name" in fields and payload.name is not None:
        name = payload.name.strip()
        if _duplicate_name(db, name, exclude_id=collection.id):
            raise HTTPException(status_code=409, detail="Collection already exists")
        collection.name = name
    if "color" in fields:
        collection.color = payload.color

    db.commit()
    db.refresh(collection)
    return CollectionOut.model_validate(collection)


@router.delete("/{collection_id}", status_code=204)
def delete_collection(collection_id: int, db: Session = Depends(get_db)) -> Response:
    collection = db.get(Collection, collection_id)
    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found")
    db.execute(
        delete(VocabCollection).where(
            VocabCollection.collection_id == collection.id
        )
    )
    db.delete(collection)
    db.commit()
    return Response(status_code=204)
