"""Helpers shared by vocabulary, collection, and tag endpoints."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Collection, Tag


def get_or_create_collection(
    db: Session, name: str, color: str | None = None
) -> Collection:
    clean = name.strip()
    collection = db.execute(
        select(Collection).where(func.lower(Collection.name) == clean.lower())
    ).scalar_one_or_none()
    if collection is None:
        collection = Collection(name=clean, color=color)
        db.add(collection)
        db.flush()
    elif color is not None:
        collection.color = color
    return collection


def get_or_create_tag(db: Session, name: str) -> Tag | None:
    clean = name.strip()
    if not clean:
        return None
    tag = db.execute(
        select(Tag).where(func.lower(Tag.name) == clean.lower())
    ).scalar_one_or_none()
    if tag is None:
        tag = Tag(name=clean)
        db.add(tag)
        db.flush()
    return tag
