"""Flashcard and SM-2 spaced-repetition endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..models import Card, DictEntry, Review, Sense, Setting, VocabItem
from ..schemas import (
    CardCreateRequest,
    CardOut,
    CardUpdateRequest,
    ReviewOut,
    ReviewRequest,
    SrsBulkResponse,
    SrsSettings,
    SrsSettingsUpdate,
    SrsStats,
)
from ..services.search import entry_to_out
from ..services.srs import schedule_review

router = APIRouter(prefix="/srs", tags=["srs"])

_DAILY_TARGET_KEY = "srs_daily_target"
_DEFAULT_DAILY_TARGET = 20


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _day_start(now: datetime) -> datetime:
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def _daily_target(db: Session) -> int:
    setting = db.get(Setting, _DAILY_TARGET_KEY)
    if setting is None:
        return _DEFAULT_DAILY_TARGET
    try:
        return max(1, int(setting.value))
    except ValueError:
        return _DEFAULT_DAILY_TARGET


def _card_out(db: Session, card: Card) -> CardOut:
    vocab = db.get(VocabItem, card.vocab_item_id)
    reading: str | None = None
    meanings: list[str] = []
    if vocab is not None and vocab.entry_id is not None:
        entry = db.execute(
            select(DictEntry)
            .where(DictEntry.id == vocab.entry_id)
            .options(
                selectinload(DictEntry.forms),
                selectinload(DictEntry.senses).selectinload(Sense.glosses),
            )
        ).scalar_one_or_none()
        if entry is not None:
            entry_out = entry_to_out(entry)
            reading = entry_out.readings[0] if entry_out.readings else None
            meanings = entry_out.meanings[:5]

    return CardOut(
        id=card.id,
        vocab_item_id=card.vocab_item_id,
        format=card.format,
        ease=card.ease,
        interval_days=card.interval_days,
        reps=card.reps,
        lapses=card.lapses,
        due_at=card.due_at,
        suspended=card.suspended,
        surface=vocab.surface if vocab is not None else "",
        reading=reading,
        meanings=meanings,
        vocab_state=vocab.state if vocab is not None else "new",
        notes=vocab.notes if vocab is not None else "",
        favorite=vocab.favorite if vocab is not None else False,
    )


def _find_card(db: Session, vocab_item_id: int, card_format: str) -> Card | None:
    return db.execute(
        select(Card).where(
            Card.vocab_item_id == vocab_item_id,
            Card.format == card_format,
        )
    ).scalar_one_or_none()


def _due_count(db: Session, now: datetime) -> int:
    return int(
        db.execute(
            select(func.count(Card.id)).where(
                Card.suspended.is_(False),
                or_(Card.due_at.is_(None), Card.due_at <= now),
            )
        ).scalar_one()
    )


def _today_reviews(db: Session, now: datetime) -> list[Review]:
    start = _day_start(now)
    end = start + timedelta(days=1)
    return (
        db.execute(
            select(Review).where(
                Review.reviewed_at >= start,
                Review.reviewed_at < end,
            )
        )
        .scalars()
        .all()
    )


def _stats(db: Session, now: datetime) -> SrsStats:
    reviews = _today_reviews(db, now)
    correct = sum(1 for review in reviews if review.rating >= 3)
    total_cards = int(db.execute(select(func.count(Card.id))).scalar_one())
    suspended = int(
        db.execute(
            select(func.count(Card.id)).where(Card.suspended.is_(True))
        ).scalar_one()
    )
    return SrsStats(
        total_cards=total_cards,
        due_count=_due_count(db, now),
        reviewed_today=len(reviews),
        daily_target=_daily_target(db),
        accuracy_today=round((correct / len(reviews)) * 100) if reviews else 0,
        suspended=suspended,
    )


@router.get("/settings", response_model=SrsSettings)
def get_settings(db: Session = Depends(get_db)) -> SrsSettings:
    return SrsSettings(daily_target=_daily_target(db))


@router.put("/settings", response_model=SrsSettings)
def update_settings(
    payload: SrsSettingsUpdate, db: Session = Depends(get_db)
) -> SrsSettings:
    setting = db.get(Setting, _DAILY_TARGET_KEY)
    if setting is None:
        setting = Setting(key=_DAILY_TARGET_KEY, value=str(payload.daily_target))
        db.add(setting)
    else:
        setting.value = str(payload.daily_target)
    db.commit()
    return SrsSettings(daily_target=payload.daily_target)


@router.get("/stats", response_model=SrsStats)
def get_stats(db: Session = Depends(get_db)) -> SrsStats:
    return _stats(db, _now())


@router.get("/queue", response_model=list[CardOut])
def get_queue(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[CardOut]:
    now = _now()
    cards = (
        db.execute(
            select(Card)
            .where(
                Card.suspended.is_(False),
                or_(Card.due_at.is_(None), Card.due_at <= now),
            )
            .order_by(Card.due_at, Card.id)
            .limit(limit)
        )
        .scalars()
        .all()
    )
    return [_card_out(db, card) for card in cards]


@router.get("/cards", response_model=list[CardOut])
def list_cards(
    due_only: bool = False,
    suspended: bool | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[CardOut]:
    stmt = select(Card)
    if due_only:
        stmt = stmt.where(
            Card.suspended.is_(False),
            or_(Card.due_at.is_(None), Card.due_at <= _now()),
        )
    if suspended is not None:
        stmt = stmt.where(Card.suspended.is_(suspended))
    cards = (
        db.execute(stmt.order_by(Card.due_at, Card.id).offset(offset).limit(limit))
        .scalars()
        .all()
    )
    return [_card_out(db, card) for card in cards]


@router.post("/cards/from-vault", response_model=SrsBulkResponse)
def create_cards_from_vault(db: Session = Depends(get_db)) -> SrsBulkResponse:
    now = _now()
    vocab_ids = db.execute(select(VocabItem.id).order_by(VocabItem.id)).scalars().all()
    created = existing = 0
    for vocab_id in vocab_ids:
        if _find_card(db, vocab_id, "recall") is not None:
            existing += 1
            continue
        db.add(
            Card(
                vocab_item_id=vocab_id,
                format="recall",
                due_at=now,
            )
        )
        created += 1
    db.commit()
    return SrsBulkResponse(
        created=created,
        existing=existing,
        total=len(vocab_ids),
    )


@router.post("/cards", response_model=CardOut)
def create_card(
    payload: CardCreateRequest, db: Session = Depends(get_db)
) -> CardOut:
    vocab = db.get(VocabItem, payload.vocab_item_id)
    if vocab is None:
        raise HTTPException(status_code=404, detail="Vocab item not found")

    card = _find_card(db, vocab.id, payload.format)
    if card is None:
        card = Card(
            vocab_item_id=vocab.id,
            format=payload.format,
            due_at=_now(),
        )
        db.add(card)
        db.commit()
        db.refresh(card)
    return _card_out(db, card)


@router.get("/reviews", response_model=list[ReviewOut])
def list_reviews(
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[ReviewOut]:
    reviews = (
        db.execute(
            select(Review).order_by(Review.reviewed_at.desc(), Review.id.desc()).limit(limit)
        )
        .scalars()
        .all()
    )
    result: list[ReviewOut] = []
    for review in reviews:
        card = db.get(Card, review.card_id)
        if card is None:
            continue
        result.append(
            ReviewOut(
                id=review.id,
                card_id=review.card_id,
                rating=review.rating,
                reviewed_at=review.reviewed_at,
                elapsed_ms=review.elapsed_ms,
                prev_interval=review.prev_interval,
                next_interval=review.next_interval,
                card=_card_out(db, card),
            )
        )
    return result


@router.get("/cards/{card_id}", response_model=CardOut)
def get_card(card_id: int, db: Session = Depends(get_db)) -> CardOut:
    card = db.get(Card, card_id)
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return _card_out(db, card)


@router.patch("/cards/{card_id}", response_model=CardOut)
def update_card(
    card_id: int, payload: CardUpdateRequest, db: Session = Depends(get_db)
) -> CardOut:
    card = db.get(Card, card_id)
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")
    card.suspended = payload.suspended
    db.commit()
    db.refresh(card)
    return _card_out(db, card)


@router.delete("/cards/{card_id}", status_code=204)
def delete_card(card_id: int, db: Session = Depends(get_db)) -> Response:
    card = db.get(Card, card_id)
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")
    db.delete(card)
    db.commit()
    return Response(status_code=204)


@router.post("/cards/{card_id}/review", response_model=ReviewOut)
def review_card(
    card_id: int, payload: ReviewRequest, db: Session = Depends(get_db)
) -> ReviewOut:
    card = db.get(Card, card_id)
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")

    now = _now()
    prev_interval = card.interval_days
    result = schedule_review(
        ease=card.ease,
        interval_days=card.interval_days,
        reps=card.reps,
        lapses=card.lapses,
        rating=payload.rating,
        now=now,
    )

    card.ease = result.ease
    card.interval_days = result.interval_days
    card.reps = result.reps
    card.lapses = result.lapses
    card.due_at = result.due_at

    review = Review(
        card_id=card.id,
        rating=payload.rating,
        reviewed_at=now,
        elapsed_ms=payload.elapsed_ms,
        prev_interval=prev_interval,
        next_interval=result.interval_days,
    )
    db.add(review)
    db.commit()
    db.refresh(card)
    db.refresh(review)

    return ReviewOut(
        id=review.id,
        card_id=review.card_id,
        rating=review.rating,
        reviewed_at=review.reviewed_at,
        elapsed_ms=review.elapsed_ms,
        prev_interval=review.prev_interval,
        next_interval=review.next_interval,
        card=_card_out(db, card),
    )
