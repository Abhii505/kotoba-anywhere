from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.services.srs import schedule_review

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


def test_new_card_good_then_good_then_good():
    first = schedule_review(
        ease=2.5, interval_days=0, reps=0, lapses=0, rating=3, now=NOW
    )
    assert first.interval_days == 1
    assert first.reps == 1
    assert first.ease == 2.5
    assert first.due_at == NOW + timedelta(days=1)

    second = schedule_review(
        ease=first.ease,
        interval_days=first.interval_days,
        reps=first.reps,
        lapses=first.lapses,
        rating=3,
        now=NOW,
    )
    assert second.interval_days == 6
    assert second.reps == 2

    third = schedule_review(
        ease=second.ease,
        interval_days=second.interval_days,
        reps=second.reps,
        lapses=second.lapses,
        rating=3,
        now=NOW,
    )
    assert third.interval_days == 15
    assert third.reps == 3
    assert third.ease == 2.5


def test_easy_and_hard_adjust_ease():
    easy = schedule_review(
        ease=2.5, interval_days=15, reps=3, lapses=0, rating=4, now=NOW
    )
    assert easy.ease == 2.6
    assert easy.interval_days == 38
    assert easy.due_at == NOW + timedelta(days=38)

    hard = schedule_review(
        ease=2.5, interval_days=6, reps=2, lapses=0, rating=2, now=NOW
    )
    assert hard.ease == 2.36
    assert hard.interval_days == 15


def test_again_resets_reps_and_uses_short_delay():
    result = schedule_review(
        ease=2.7, interval_days=30, reps=4, lapses=2, rating=1, now=NOW
    )
    assert result.ease == 2.7
    assert result.interval_days == 0
    assert result.reps == 0
    assert result.lapses == 3
    assert result.due_at == NOW + timedelta(minutes=10)


def test_ease_floor_and_invalid_rating():
    result = schedule_review(
        ease=1.3, interval_days=1, reps=1, lapses=0, rating=2, now=NOW
    )
    assert result.ease == 1.3

    with pytest.raises(ValueError):
        schedule_review(
            ease=2.5, interval_days=0, reps=0, lapses=0, rating=5, now=NOW
        )
