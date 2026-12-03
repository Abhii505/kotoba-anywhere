"""Aggregated study statistics for the JLPT dashboard."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Card, DictEntry, PracticeAttempt, PracticeTest, Review, VocabItem
from ..schemas import (
    JlptLevelStats,
    JlptStats,
    PracticeCategoryStats,
    StatsActivityDay,
    StatsSummary,
)

router = APIRouter(prefix="/stats", tags=["stats"])

LEVELS = ("N5", "N4", "N3", "N2", "N1")
_ACTIVITY_DAYS = 30


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _pct(correct: int, total: int) -> int:
    return round((correct / total) * 100) if total else 0


def _as_date(value: object) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _study_dates(db: Session) -> set[date]:
    review_dates = db.execute(
        select(func.date(Review.reviewed_at)).distinct()
    ).scalars()
    practice_dates = db.execute(
        select(func.date(PracticeAttempt.completed_at)).distinct()
    ).scalars()
    dates = {_as_date(value) for value in [*review_dates, *practice_dates]}
    return {value for value in dates if value is not None}


def _longest_streak(dates: set[date]) -> int:
    longest = 0
    current = 0
    previous: date | None = None
    for day in sorted(dates):
        current = current + 1 if previous and (day - previous).days == 1 else 1
        longest = max(longest, current)
        previous = day
    return longest


def _current_streak(dates: set[date], today: date) -> int:
    cursor = today if today in dates else today - timedelta(days=1)
    streak = 0
    while cursor in dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def _activity(db: Session, now: datetime) -> list[StatsActivityDay]:
    today = now.date()
    start = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(
        days=_ACTIVITY_DAYS - 1
    )
    review_map: dict[str, tuple[int, int]] = {}
    for day, total, correct in db.execute(
        select(
            func.date(Review.reviewed_at),
            func.count(Review.id),
            func.coalesce(
                func.sum(case((Review.rating >= 3, 1), else_=0)),
                0,
            ),
        )
        .where(Review.reviewed_at >= start)
        .group_by(func.date(Review.reviewed_at))
    ).all():
        key = str(day)[:10]
        review_map[key] = (int(total), int(correct))

    practice_map: dict[str, tuple[int, int, int]] = {}
    for day, attempts, questions, correct in db.execute(
        select(
            func.date(PracticeAttempt.completed_at),
            func.count(PracticeAttempt.id),
            func.coalesce(func.sum(PracticeAttempt.total), 0),
            func.coalesce(func.sum(PracticeAttempt.score), 0),
        )
        .where(PracticeAttempt.completed_at >= start)
        .group_by(func.date(PracticeAttempt.completed_at))
    ).all():
        key = str(day)[:10]
        practice_map[key] = (int(attempts), int(questions), int(correct))

    activity: list[StatsActivityDay] = []
    for offset in range(_ACTIVITY_DAYS - 1, -1, -1):
        day = today - timedelta(days=offset)
        key = day.isoformat()
        reviews, _ = review_map.get(key, (0, 0))
        attempts, questions, correct = practice_map.get(key, (0, 0, 0))
        activity.append(
            StatsActivityDay(
                date=key,
                reviews=reviews,
                practice_attempts=attempts,
                practice_questions=questions,
                practice_correct=correct,
            )
        )
    return activity


@router.get("/summary", response_model=StatsSummary)
def get_summary(db: Session = Depends(get_db)) -> StatsSummary:
    now = _now()
    today = now.date()

    states = dict(
        db.execute(
            select(VocabItem.state, func.count(VocabItem.id)).group_by(VocabItem.state)
        ).all()
    )
    total_vocab = sum(int(value) for value in states.values())

    total_cards = int(
        db.execute(select(func.count(Card.id))).scalar_one()
    )
    due_cards = int(
        db.execute(
            select(func.count(Card.id)).where(
                Card.suspended.is_(False),
                or_(Card.due_at.is_(None), Card.due_at <= now),
            )
        ).scalar_one()
    )

    total_reviews, total_correct = db.execute(
        select(
            func.count(Review.id),
            func.coalesce(
                func.sum(case((Review.rating >= 3, 1), else_=0)),
                0,
            ),
        )
    ).one()
    practice_attempts, practice_questions, practice_correct = db.execute(
        select(
            func.count(PracticeAttempt.id),
            func.coalesce(func.sum(PracticeAttempt.total), 0),
            func.coalesce(func.sum(PracticeAttempt.score), 0),
        )
    ).one()

    jlpt_labeled = int(
        db.execute(
            select(func.count(DictEntry.id)).where(DictEntry.jlpt.is_not(None))
        ).scalar_one()
    )
    unlabeled_vocab = int(
        db.execute(
            select(func.count(VocabItem.id))
            .outerjoin(DictEntry, VocabItem.entry_id == DictEntry.id)
            .where(
                or_(
                    VocabItem.entry_id.is_(None),
                    DictEntry.jlpt.is_(None),
                )
            )
        ).scalar_one()
    )

    dates = _study_dates(db)
    activity = _activity(db, now)
    today_activity = activity[-1] if activity else None
    reviews_today = today_activity.reviews if today_activity else 0
    today_correct = 0
    if today_activity and reviews_today:
        review_rows = db.execute(
            select(
                func.coalesce(
                    func.sum(case((Review.rating >= 3, 1), else_=0)),
                    0,
                )
            ).where(func.date(Review.reviewed_at) == today.isoformat())
        ).scalar_one()
        today_correct = int(review_rows)

    return StatsSummary(
        total_vocab=total_vocab,
        new_vocab=int(states.get("new", 0)),
        seen_vocab=int(states.get("seen", 0)),
        known_vocab=int(states.get("known", 0)),
        total_cards=total_cards,
        due_cards=due_cards,
        total_reviews=int(total_reviews),
        reviews_today=reviews_today,
        accuracy_today=_pct(today_correct, reviews_today),
        review_accuracy=_pct(int(total_correct), int(total_reviews)),
        study_streak=_current_streak(dates, today),
        longest_streak=_longest_streak(dates),
        study_days=len(dates),
        practice_attempts=int(practice_attempts),
        practice_questions=int(practice_questions),
        practice_correct=int(practice_correct),
        practice_accuracy=_pct(int(practice_correct), int(practice_questions)),
        jlpt_labeled=jlpt_labeled,
        unlabeled_vocab=unlabeled_vocab,
        activity=activity,
    )


@router.get("/jlpt", response_model=JlptStats)
def get_jlpt(db: Session = Depends(get_db)) -> JlptStats:
    now = _now()
    levels = {
        level: {
            "dict_total": 0,
            "vocab_total": 0,
            "vocab_new": 0,
            "vocab_seen": 0,
            "vocab_known": 0,
            "cards_total": 0,
            "cards_due": 0,
            "reviews_total": 0,
            "reviews_correct": 0,
            "practice_tests": 0,
            "practice_attempts": 0,
            "practice_questions": 0,
            "practice_correct": 0,
        }
        for level in LEVELS
    }

    for level, count in db.execute(
        select(DictEntry.jlpt, func.count(DictEntry.id))
        .where(DictEntry.jlpt.in_(LEVELS))
        .group_by(DictEntry.jlpt)
    ).all():
        levels[level]["dict_total"] = int(count)

    for level, state, count in db.execute(
        select(DictEntry.jlpt, VocabItem.state, func.count(VocabItem.id))
        .join(VocabItem, VocabItem.entry_id == DictEntry.id)
        .where(DictEntry.jlpt.in_(LEVELS))
        .group_by(DictEntry.jlpt, VocabItem.state)
    ).all():
        bucket = levels[level]
        bucket["vocab_total"] += int(count)
        key = f"vocab_{state}"
        if key in bucket:
            bucket[key] += int(count)

    for level, count in db.execute(
        select(DictEntry.jlpt, func.count(Card.id))
        .join(VocabItem, Card.vocab_item_id == VocabItem.id)
        .join(DictEntry, VocabItem.entry_id == DictEntry.id)
        .where(DictEntry.jlpt.in_(LEVELS))
        .group_by(DictEntry.jlpt)
    ).all():
        levels[level]["cards_total"] = int(count)

    for level, count in db.execute(
        select(DictEntry.jlpt, func.count(Card.id))
        .join(VocabItem, Card.vocab_item_id == VocabItem.id)
        .join(DictEntry, VocabItem.entry_id == DictEntry.id)
        .where(
            DictEntry.jlpt.in_(LEVELS),
            Card.suspended.is_(False),
            or_(Card.due_at.is_(None), Card.due_at <= now),
        )
        .group_by(DictEntry.jlpt)
    ).all():
        levels[level]["cards_due"] = int(count)

    for level, total, correct in db.execute(
        select(
            DictEntry.jlpt,
            func.count(Review.id),
            func.coalesce(
                func.sum(case((Review.rating >= 3, 1), else_=0)),
                0,
            ),
        )
        .join(Card, Review.card_id == Card.id)
        .join(VocabItem, Card.vocab_item_id == VocabItem.id)
        .join(DictEntry, VocabItem.entry_id == DictEntry.id)
        .where(DictEntry.jlpt.in_(LEVELS))
        .group_by(DictEntry.jlpt)
    ).all():
        levels[level]["reviews_total"] = int(total)
        levels[level]["reviews_correct"] = int(correct)

    for level, tests, attempts, questions, correct in db.execute(
        select(
            PracticeTest.level,
            func.count(func.distinct(PracticeTest.id)),
            func.count(PracticeAttempt.id),
            func.coalesce(func.sum(PracticeAttempt.total), 0),
            func.coalesce(func.sum(PracticeAttempt.score), 0),
        )
        .outerjoin(PracticeAttempt, PracticeAttempt.test_id == PracticeTest.id)
        .where(PracticeTest.level.in_(LEVELS))
        .group_by(PracticeTest.level)
    ).all():
        bucket = levels[level]
        bucket["practice_tests"] = int(tests)
        bucket["practice_attempts"] = int(attempts)
        bucket["practice_questions"] = int(questions)
        bucket["practice_correct"] = int(correct)

    categories: list[PracticeCategoryStats] = []
    for category, tests, attempts, questions, correct in db.execute(
        select(
            PracticeTest.category,
            func.count(func.distinct(PracticeTest.id)),
            func.count(PracticeAttempt.id),
            func.coalesce(func.sum(PracticeAttempt.total), 0),
            func.coalesce(func.sum(PracticeAttempt.score), 0),
        )
        .outerjoin(PracticeAttempt, PracticeAttempt.test_id == PracticeTest.id)
        .group_by(PracticeTest.category)
        .order_by(PracticeTest.category)
    ).all():
        categories.append(
            PracticeCategoryStats(
                category=category,
                tests=int(tests),
                attempts=int(attempts),
                questions=int(questions),
                correct=int(correct),
                accuracy=_pct(int(correct), int(questions)),
            )
        )

    return JlptStats(
        levels=[
            JlptLevelStats(
                level=level,
                **levels[level],
                review_accuracy=_pct(
                    levels[level]["reviews_correct"],
                    levels[level]["reviews_total"],
                ),
                practice_accuracy=_pct(
                    levels[level]["practice_correct"],
                    levels[level]["practice_questions"],
                ),
            )
            for level in LEVELS
        ],
        categories=categories,
    )
