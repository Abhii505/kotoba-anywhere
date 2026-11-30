"""Vocabulary tag endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Tag, VocabTag
from ..schemas import TagCreate, TagOut, TagUpdate

router = APIRouter(prefix="/tags", tags=["tags"])


def _duplicate_name(db: Session, name: str, exclude_id: int | None = None) -> bool:
    stmt = select(Tag.id).where(func.lower(Tag.name) == name.lower())
    if exclude_id is not None:
        stmt = stmt.where(Tag.id != exclude_id)
    return db.execute(stmt).first() is not None


@router.get("", response_model=list[TagOut])
def list_tags(db: Session = Depends(get_db)) -> list[TagOut]:
    tags = db.execute(select(Tag).order_by(Tag.name)).scalars().all()
    return [TagOut.model_validate(tag) for tag in tags]


@router.post("", response_model=TagOut)
def create_tag(payload: TagCreate, db: Session = Depends(get_db)) -> TagOut:
    name = payload.name.strip()
    if _duplicate_name(db, name):
        raise HTTPException(status_code=409, detail="Tag already exists")
    tag = Tag(name=name)
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return TagOut.model_validate(tag)


@router.patch("/{tag_id}", response_model=TagOut)
def update_tag(
    tag_id: int, payload: TagUpdate, db: Session = Depends(get_db)
) -> TagOut:
    tag = db.get(Tag, tag_id)
    if tag is None:
        raise HTTPException(status_code=404, detail="Tag not found")
    name = payload.name.strip()
    if _duplicate_name(db, name, exclude_id=tag.id):
        raise HTTPException(status_code=409, detail="Tag already exists")
    tag.name = name
    db.commit()
    db.refresh(tag)
    return TagOut.model_validate(tag)


@router.delete("/{tag_id}", status_code=204)
def delete_tag(tag_id: int, db: Session = Depends(get_db)) -> Response:
    tag = db.get(Tag, tag_id)
    if tag is None:
        raise HTTPException(status_code=404, detail="Tag not found")
    db.execute(delete(VocabTag).where(VocabTag.tag_id == tag.id))
    db.delete(tag)
    db.commit()
    return Response(status_code=204)
