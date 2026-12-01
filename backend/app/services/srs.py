"""Deterministic SM-2 scheduling for vocabulary cards."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

MIN_EASE = 1.3
RATING_QUALITY = {1: 1, 2: 3, 3: 4, 4: 5}
VALID_RATINGS = frozenset(RATING_QUALITY)


@dataclass(frozen=True)
class ScheduleResult:
    ease: float
    interval_days: int
    reps: int
    lapses: int
    due_at: datetime


def schedule_review(
    *,
    ease: float,
    interval_days: int,
    reps: int,
    lapses: int,
    rating: int,
    now: datetime,
) -> ScheduleResult:
    if rating not in RATING_QUALITY:
        raise ValueError("rating must be 1, 2, 3, or 4")

    quality = RATING_QUALITY[rating]

    if quality < 3:
        return ScheduleResult(
            ease=ease,
            interval_days=0,
            reps=0,
            lapses=lapses + 1,
            due_at=now + timedelta(minutes=10),
        )

    delta = 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)
    new_ease = round(max(MIN_EASE, ease + delta), 4)

    if reps == 0:
        next_interval = 1
    elif reps == 1:
        next_interval = 6
    else:
        next_interval = max(1, round(interval_days * ease))

    return ScheduleResult(
        ease=new_ease,
        interval_days=next_interval,
        reps=reps + 1,
        lapses=lapses,
        due_at=now + timedelta(days=next_interval),
    )
