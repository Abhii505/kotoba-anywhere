"""Guided N5-N2 roadmap catalog and progress calculations."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..models import (
    Card,
    DictEntry,
    PracticeAttempt,
    PracticeTest,
    Review,
    RoadmapProgress,
    Sentence,
    SentenceLink,
    SentenceToken,
    Setting,
    VocabItem,
    utcnow,
)
from ..schemas import (
    RoadmapLevelOut,
    RoadmapPlanOut,
    RoadmapProgressOut,
    RoadmapSkillOut,
    RoadmapTodayOut,
    RoadmapTodayTask,
)

ROADMAP_LEVELS = ("N5", "N4", "N3", "N2")
SKILL_KEYS = (
    "vocabulary",
    "kanji",
    "grammar",
    "reading",
    "listening",
    "sentences",
    "review",
)
PRACTICE_SKILLS = ("grammar", "reading", "listening")
SKILL_LABELS = {
    "vocabulary": "Vocabulary",
    "kanji": "Kanji",
    "grammar": "Grammar",
    "reading": "Reading",
    "listening": "Listening",
    "sentences": "Sentences & output",
    "review": "Spaced review",
}
SENTENCE_CHECKIN_GOAL = 20

_DEFAULTS = {
    "roadmap_active_level": "N5",
    "roadmap_daily_minutes": "20",
    "roadmap_target_date": "",
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _pct(part: int, total: int) -> int:
    return round((part / total) * 100) if total else 0


def _setting(db: Session, key: str) -> str:
    row = db.get(Setting, key)
    return row.value if row is not None else _DEFAULTS[key]


def _set_setting(db: Session, key: str, value: str) -> None:
    row = db.get(Setting, key)
    if row is None:
        db.add(Setting(key=key, value=value))
    else:
        row.value = value


def get_plan(db: Session) -> RoadmapPlanOut:
    active = _setting(db, "roadmap_active_level")
    if active not in ROADMAP_LEVELS:
        active = "N5"
    try:
        minutes = int(_setting(db, "roadmap_daily_minutes"))
    except ValueError:
        minutes = 20
    minutes = max(5, min(240, minutes))
    raw_target = _setting(db, "roadmap_target_date")
    target: date | None = None
    if raw_target:
        try:
            target = date.fromisoformat(raw_target)
        except ValueError:
            target = None
    return RoadmapPlanOut(
        active_level=active,
        daily_minutes=minutes,
        target_date=target,
        onboarded=db.get(Setting, "roadmap_active_level") is not None,
    )


def update_plan(
    db: Session,
    *,
    active_level: str | None,
    daily_minutes: int | None,
    target_date: date | None,
    fields: set[str],
) -> RoadmapPlanOut:
    if active_level is not None:
        _set_setting(db, "roadmap_active_level", active_level)
    if daily_minutes is not None:
        _set_setting(db, "roadmap_daily_minutes", str(daily_minutes))
    if "target_date" in fields:
        _set_setting(db, "roadmap_target_date", target_date.isoformat() if target_date else "")
    db.commit()
    return get_plan(db)


def _level_data(db: Session, now: datetime) -> dict[str, Any]:
    vocab_total = dict(
        db.execute(
            select(DictEntry.jlpt, func.count(DictEntry.id))
            .where(DictEntry.jlpt.in_(ROADMAP_LEVELS))
            .group_by(DictEntry.jlpt)
        ).all()
    )
    vocab_state: dict[str, dict[str, int]] = {level: {} for level in ROADMAP_LEVELS}
    for level, state, count in db.execute(
        select(DictEntry.jlpt, VocabItem.state, func.count(VocabItem.id))
        .join(VocabItem, VocabItem.entry_id == DictEntry.id)
        .where(DictEntry.jlpt.in_(ROADMAP_LEVELS))
        .group_by(DictEntry.jlpt, VocabItem.state)
    ).all():
        vocab_state[level][state] = int(count)

    cards_due = dict(
        db.execute(
            select(DictEntry.jlpt, func.count(Card.id))
            .join(VocabItem, Card.vocab_item_id == VocabItem.id)
            .join(DictEntry, VocabItem.entry_id == DictEntry.id)
            .where(
                DictEntry.jlpt.in_(ROADMAP_LEVELS),
                Card.suspended.is_(False),
                or_(Card.due_at.is_(None), Card.due_at <= now),
            )
            .group_by(DictEntry.jlpt)
        ).all()
    )
    reviews_total = dict(
        db.execute(
            select(DictEntry.jlpt, func.count(Review.id))
            .join(Card, Review.card_id == Card.id)
            .join(VocabItem, Card.vocab_item_id == VocabItem.id)
            .join(DictEntry, VocabItem.entry_id == DictEntry.id)
            .where(DictEntry.jlpt.in_(ROADMAP_LEVELS))
            .group_by(DictEntry.jlpt)
        ).all()
    )

    tests: dict[tuple[str, str], int] = {}
    for level, category, count in db.execute(
        select(PracticeTest.level, PracticeTest.category, func.count(PracticeTest.id))
        .where(PracticeTest.level.in_(ROADMAP_LEVELS))
        .group_by(PracticeTest.level, PracticeTest.category)
    ).all():
        tests[(level, category)] = int(count)

    attempted: dict[tuple[str, str], int] = {}
    for level, category, count in db.execute(
        select(
            PracticeTest.level,
            PracticeTest.category,
            func.count(func.distinct(PracticeTest.id)),
        )
        .join(PracticeAttempt, PracticeAttempt.test_id == PracticeTest.id)
        .where(PracticeTest.level.in_(ROADMAP_LEVELS))
        .group_by(PracticeTest.level, PracticeTest.category)
    ).all():
        attempted[(level, category)] = int(count)

    sentences = dict(
        db.execute(
            select(DictEntry.jlpt, func.count(func.distinct(SentenceToken.sentence_id)))
            .join(SentenceToken, SentenceToken.entry_id == DictEntry.id)
            .join(Sentence, Sentence.id == SentenceToken.sentence_id)
            .where(
                DictEntry.jlpt.in_(ROADMAP_LEVELS),
                Sentence.lang == "jpn",
            )
            .group_by(DictEntry.jlpt)
        ).all()
    )

    checkins: dict[tuple[str, str], int] = {}
    for level, skill, count in db.execute(
        select(RoadmapProgress.level, RoadmapProgress.skill, func.count(RoadmapProgress.id))
        .where(RoadmapProgress.level.in_(ROADMAP_LEVELS))
        .group_by(RoadmapProgress.level, RoadmapProgress.skill)
    ).all():
        checkins[(level, skill)] = int(count)

    return {
        "vocab_total": vocab_total,
        "vocab_state": vocab_state,
        "cards_due": cards_due,
        "reviews_total": reviews_total,
        "tests": tests,
        "attempted": attempted,
        "sentences": sentences,
        "checkins": checkins,
    }


def _skill(
    *,
    level: str,
    skill: str,
    availability: str,
    available_count: int,
    unit: str,
    detail: str,
    progress: int | None,
    action: str = "none",
    progress_label: str | None = None,
) -> RoadmapSkillOut:
    return RoadmapSkillOut(
        skill=skill,
        label=SKILL_LABELS[skill],
        availability=availability,
        available_count=available_count,
        unit=unit,
        detail=detail,
        progress_percent=progress,
        progress_label=progress_label,
        action=action,
    )


def _build_level(db: Session, level: str, data: dict[str, Any]) -> RoadmapLevelOut:
    total = int(data["vocab_total"].get(level, 0))
    states = data["vocab_state"].get(level, {})
    tracked = sum(states.values())
    known = int(states.get("known", 0))
    due = int(data["cards_due"].get(level, 0))
    reviews = int(data["reviews_total"].get(level, 0))
    sentence_count = int(data["sentences"].get(level, 0))
    sentence_done = int(data["checkins"].get((level, "sentences"), 0))

    skills: list[RoadmapSkillOut] = [
        _skill(
            level=level,
            skill="vocabulary",
            availability="available" if total else "missing",
            available_count=total,
            unit="words",
            detail=(
                f"{tracked} tracked, {known} known in the community JLPT word list."
                if total
                else "No vocabulary entries carry this JLPT label yet."
            ),
            progress=_pct(known, total),
            action="vocabulary",
        ),
        _skill(
            level=level,
            skill="review",
            availability="available" if total else "missing",
            available_count=due,
            unit="cards due",
            detail=f"{reviews} reviews logged for this level.",
            progress=None,
            action="flashcards",
        ),
    ]

    for skill in PRACTICE_SKILLS:
        count = int(data["tests"].get((level, skill), 0))
        done = int(data["attempted"].get((level, skill), 0))
        skills.append(
            _skill(
                level=level,
                skill=skill,
                availability="practice_only" if count else "missing",
                available_count=count,
                unit="practice tests",
                detail=(
                    f"{done}/{count} imported practice tests attempted."
                    if count
                    else "No imported lessons or practice tests yet."
                ),
                progress=_pct(done, count) if count else 0,
                action="practice" if count else "none",
            )
        )

    kanji_count = int(data["tests"].get((level, "kanji"), 0))
    kanji_done = int(data["attempted"].get((level, "kanji"), 0))
    skills.insert(
        2,
        _skill(
            level=level,
            skill="kanji",
            availability="practice_only" if kanji_count else "unclear",
            available_count=kanji_count,
            unit="practice tests",
            detail=(
                f"{kanji_done}/{kanji_count} imported kanji practice tests attempted; "
                "no curated N-level kanji list is available."
                if kanji_count
                else "No trustworthy N-level kanji mapping yet; old JLPT labels are not used."
            ),
            progress=_pct(kanji_done, kanji_count) if kanji_count else None,
            action="practice" if kanji_count else "none",
        ),
    )

    skills.append(
        _skill(
            level=level,
            skill="sentences",
            availability="available" if sentence_count else "missing",
            available_count=sentence_count,
            unit="sentences",
            detail=(
                f"{sentence_done}/{SENTENCE_CHECKIN_GOAL} sentence check-ins logged; "
                f"{sentence_count} sentences contain a linked word at this level."
                if sentence_count
                else "No sentence rows link to words at this level."
            ),
            progress=_pct(min(sentence_done, SENTENCE_CHECKIN_GOAL), SENTENCE_CHECKIN_GOAL),
            action="sentences" if sentence_count else "none",
        )
    )

    gaps: list[str] = []
    if total == 0:
        gaps.append("Vocabulary")
    for skill in PRACTICE_SKILLS:
        if not data["tests"].get((level, skill), 0):
            gaps.append(SKILL_LABELS[skill])
    if not data["tests"].get((level, "kanji"), 0):
        gaps.append("Kanji mapping")
    if sentence_count == 0:
        gaps.append("Sentences")

    scored = [row.progress_percent for row in skills if row.progress_percent is not None]
    progress = round(sum(scored) / len(scored)) if scored else 0
    availability = {row.availability for row in skills}
    content_status = "available"
    if "missing" in availability or "unclear" in availability:
        content_status = "partial" if total else "gap"
    elif "practice_only" in availability:
        content_status = "partial"

    return RoadmapLevelOut(
        level=level,
        label=f"JLPT {level}",
        active=False,
        content_status=content_status,
        progress_percent=progress,
        ready_to_advance=progress >= 70 and content_status != "gap",
        summary=(
            f"{total} vocabulary words and {sentence_count} linked sentences are available."
            if total
            else "No verified learning content is available for this level yet."
        ),
        gaps=gaps,
        skills=skills,
    )


def get_roadmap(db: Session) -> list[RoadmapLevelOut]:
    plan = get_plan(db)
    data = _level_data(db, _now())
    levels = [_build_level(db, level, data) for level in ROADMAP_LEVELS]
    for level in levels:
        level.active = level.level == plan.active_level
    return levels


def get_level(db: Session, level: str) -> RoadmapLevelOut:
    plan = get_plan(db)
    data = _level_data(db, _now())
    result = _build_level(db, level, data)
    result.active = level == plan.active_level
    return result


def _sentence_for_day(db: Session, level: str, day: date) -> tuple[Sentence, str | None] | None:
    count = int(
        db.execute(
            select(func.count(func.distinct(SentenceToken.sentence_id)))
            .join(Sentence, Sentence.id == SentenceToken.sentence_id)
            .join(DictEntry, SentenceToken.entry_id == DictEntry.id)
            .where(DictEntry.jlpt == level, Sentence.lang == "jpn")
        ).scalar_one()
    )
    if count == 0:
        return None
    offset = day.toordinal() % count
    row = db.execute(
        select(Sentence)
        .join(SentenceToken, SentenceToken.sentence_id == Sentence.id)
        .join(DictEntry, SentenceToken.entry_id == DictEntry.id)
        .where(DictEntry.jlpt == level, Sentence.lang == "jpn")
        .order_by(Sentence.id)
        .offset(offset)
        .limit(1)
    ).scalars().first()
    if row is None:
        return None
    translation = db.execute(
        select(Sentence.text)
        .join(SentenceLink, SentenceLink.translation_id == Sentence.id)
        .where(SentenceLink.sentence_id == row.id, Sentence.lang == "eng")
        .order_by(Sentence.id)
        .limit(1)
    ).scalar_one_or_none()
    return row, translation


def get_today(db: Session) -> RoadmapTodayOut:
    now = _now()
    today = now.date()
    plan = get_plan(db)
    level = plan.active_level
    data = _level_data(db, now)

    total = int(data["vocab_total"].get(level, 0))
    tracked = sum(data["vocab_state"].get(level, {}).values())
    due = int(data["cards_due"].get(level, 0))
    vocab_target = max(5, min(40, plan.daily_minutes // 2))

    tasks: list[RoadmapTodayTask] = [
        RoadmapTodayTask(
            key="review",
            kind="review",
            title="Clear due reviews",
            description=(
                f"{due} card{'s' if due != 1 else ''} due at {level}."
                if due
                else "No cards are due right now."
            ),
            count=due,
            target=None,
            unit="cards",
            status="available" if due else "done",
            action="flashcards",
        ),
        RoadmapTodayTask(
            key="vocabulary",
            kind="vocabulary",
            title=f"Meet {vocab_target} {level} words",
            description=(
                f"{max(0, total - tracked)} untracked words remain in the {level} list."
                if total
                else f"No {level} vocabulary list is available yet."
            ),
            count=total,
            target=vocab_target,
            unit="words",
            status="available" if total else "gap",
            action="vocabulary" if total else "none",
        ),
    ]

    test = db.execute(
        select(PracticeTest)
        .where(PracticeTest.level == level)
        .order_by(PracticeTest.category, PracticeTest.sequence, PracticeTest.id)
    ).scalars().all()
    if test:
        picked = test[today.toordinal() % len(test)]
        tasks.append(
            RoadmapTodayTask(
                key="practice",
                kind="practice",
                title=picked.title,
                description=f"{picked.category.title()} practice, {picked.question_count} questions.",
                count=picked.question_count,
                target=None,
                unit="questions",
                status="available",
                action="practice",
                practice_test_id=picked.id,
            )
        )
    else:
        tasks.append(
            RoadmapTodayTask(
                key="practice",
                kind="practice",
                title="Practice a weak skill",
                description=f"No {level} practice tests are imported yet.",
                count=0,
                target=None,
                unit="questions",
                status="gap",
                action="none",
            )
        )

    sentence = _sentence_for_day(db, level, today)
    if sentence:
        row, translation = sentence
        done = int(data["checkins"].get((level, "sentences"), 0))
        tasks.append(
            RoadmapTodayTask(
                key="sentence",
                kind="sentence",
                title="Mine one sentence",
                description=row.text,
                count=1,
                target=None,
                unit="sentence",
                status="available",
                action="sentences",
                sentence_id=row.id,
                sentence_translation=translation,
                details={"checkins": done, "goal": SENTENCE_CHECKIN_GOAL},
            )
        )
    else:
        tasks.append(
            RoadmapTodayTask(
                key="sentence",
                kind="sentence",
                title="Mine one sentence",
                description=f"No {level} linked sentence is available yet.",
                count=0,
                target=None,
                unit="sentence",
                status="gap",
                action="none",
            )
        )

    next_level = (
        ROADMAP_LEVELS[ROADMAP_LEVELS.index(level) + 1]
        if level in ROADMAP_LEVELS and level != ROADMAP_LEVELS[-1]
        else None
    )
    return RoadmapTodayOut(
        date=today,
        plan=plan,
        streak=_study_streak(db),
        tasks=tasks,
        next_level=next_level,
    )


def _study_streak(db: Session) -> int:
    dates = db.execute(
        select(func.date(Review.reviewed_at)).distinct()
    ).scalars().all()
    practice = db.execute(
        select(func.date(PracticeAttempt.completed_at)).distinct()
    ).scalars().all()
    days: set[date] = set()
    for value in [*dates, *practice]:
        try:
            days.add(date.fromisoformat(str(value)[:10]))
        except ValueError:
            continue
    cursor = date.today()
    if cursor not in days:
        cursor = cursor - timedelta(days=1)
    streak = 0
    while cursor in days:
        streak += 1
        cursor = cursor - timedelta(days=1)
    return streak


def upsert_progress(
    db: Session,
    *,
    level: str,
    skill: str,
    item_key: str,
    status: str,
    note: str,
) -> RoadmapProgressOut:
    row = db.execute(
        select(RoadmapProgress).where(
            RoadmapProgress.level == level,
            RoadmapProgress.skill == skill,
            RoadmapProgress.item_key == item_key,
        )
    ).scalar_one_or_none()
    if status == "reset":
        if row is not None:
            db.delete(row)
            db.commit()
        return RoadmapProgressOut(
            level=level,
            skill=skill,
            item_key=item_key,
            status="reset",
            note="",
            completed_at=None,
        )
    if row is None:
        row = RoadmapProgress(
            level=level,
            skill=skill,
            item_key=item_key,
            status="completed",
            note=note,
            completed_at=utcnow(),
        )
        db.add(row)
    else:
        row.status = "completed"
        row.note = note
        row.completed_at = utcnow()
    db.commit()
    db.refresh(row)
    return RoadmapProgressOut(
        level=row.level,
        skill=row.skill,
        item_key=row.item_key,
        status=row.status,
        note=row.note or "",
        completed_at=row.completed_at,
    )
