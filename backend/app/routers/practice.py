"""JLPT practice tests imported from JTest4You."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import PracticeAttempt, PracticeTest
from ..schemas import (
    PracticeBlockOut,
    PracticeQuestionResult,
    PracticeSubmitOut,
    PracticeSubmitRequest,
    PracticeTestOut,
    PracticeTestSummary,
)

router = APIRouter(prefix="/practice", tags=["practice"])


def _attempt_stats(db: Session) -> dict[int, tuple[int, int | None]]:
    rows = db.execute(
        select(
            PracticeAttempt.test_id,
            func.count(PracticeAttempt.id),
            func.max(PracticeAttempt.score),
        ).group_by(PracticeAttempt.test_id)
    ).all()
    return {row[0]: (row[1], row[2]) for row in rows}


def _summary(
    test: PracticeTest,
    attempt_count: int = 0,
    best_score: int | None = None,
) -> PracticeTestSummary:
    return PracticeTestSummary(
        id=test.id,
        category=test.category,
        title=test.title,
        slug=test.slug,
        url=test.url,
        sequence=test.sequence,
        question_count=test.question_count,
        attempt_count=attempt_count,
        best_score=best_score,
    )


def _public_blocks(test: PracticeTest) -> list[PracticeBlockOut]:
    blocks: list[PracticeBlockOut] = []
    for raw in test.blocks:
        if raw.get("type") == "question":
            blocks.append(
                PracticeBlockOut(
                    type="question",
                    number=raw.get("number"),
                    prompt=raw.get("prompt"),
                    options=raw.get("options", []),
                )
            )
        elif raw.get("type") == "text":
            blocks.append(PracticeBlockOut(type="text", text=raw.get("text")))
        elif raw.get("type") == "audio":
            blocks.append(PracticeBlockOut(type="audio", src=raw.get("src")))
        elif raw.get("type") == "image":
            blocks.append(
                PracticeBlockOut(
                    type="image", src=raw.get("src"), alt=raw.get("alt")
                )
            )
    return blocks


@router.get("/tests", response_model=list[PracticeTestSummary])
def list_tests(
    level: str = "N5",
    category: str | None = None,
    db: Session = Depends(get_db),
) -> list[PracticeTestSummary]:
    stmt = select(PracticeTest).where(PracticeTest.level == level)
    if category:
        stmt = stmt.where(PracticeTest.category == category)
    tests = db.execute(
        stmt.order_by(
            PracticeTest.category,
            PracticeTest.sequence,
            PracticeTest.id,
        )
    ).scalars().all()
    stats = _attempt_stats(db)
    return [
        _summary(test, *stats.get(test.id, (0, None)))
        for test in tests
    ]


@router.get("/tests/{test_id}", response_model=PracticeTestOut)
def get_test(test_id: int, db: Session = Depends(get_db)) -> PracticeTestOut:
    test = db.get(PracticeTest, test_id)
    if test is None:
        raise HTTPException(status_code=404, detail="Practice test not found")
    stats = _attempt_stats(db)
    attempt_count, best_score = stats.get(test.id, (0, None))
    return PracticeTestOut(
        id=test.id,
        source=test.source,
        category=test.category,
        level=test.level,
        title=test.title,
        slug=test.slug,
        url=test.url,
        question_count=test.question_count,
        blocks=_public_blocks(test),
        new_words=test.new_words,
        attempt_count=attempt_count,
        best_score=best_score,
    )


@router.post("/tests/{test_id}/submit", response_model=PracticeSubmitOut)
def submit_test(
    test_id: int,
    payload: PracticeSubmitRequest,
    db: Session = Depends(get_db),
) -> PracticeSubmitOut:
    test = db.get(PracticeTest, test_id)
    if test is None:
        raise HTTPException(status_code=404, detail="Practice test not found")

    score = 0
    results: list[PracticeQuestionResult] = []
    for block in test.blocks:
        if block.get("type") != "question":
            continue
        number = int(block["number"])
        correct = int(block["answer"])
        selected = payload.answers.get(str(number))
        if selected not in (1, 2, 3, 4):
            selected = None
        is_correct = selected == correct
        if is_correct:
            score += 1
        results.append(
            PracticeQuestionResult(
                number=number,
                selected=selected,
                correct=correct,
                is_correct=is_correct,
                explanation=block.get("explanation") or None,
            )
        )

    db.add(
        PracticeAttempt(
            test_id=test.id,
            score=score,
            total=len(results),
            answers={str(key): value for key, value in payload.answers.items()},
        )
    )
    db.commit()
    best_score = db.execute(
        select(func.max(PracticeAttempt.score)).where(
            PracticeAttempt.test_id == test.id
        )
    ).scalar_one()

    return PracticeSubmitOut(
        test_id=test.id,
        score=score,
        total=len(results),
        best_score=int(best_score or score),
        results=results,
    )
