"""Tests for the JLPT dashboard aggregations."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import Card, DictEntry, PracticeAttempt, PracticeTest, Review, VocabItem


def _entry(db, source_id: str) -> DictEntry:
    return db.execute(
        select(DictEntry).where(DictEntry.source_id == source_id)
    ).scalar_one()


def _seed_dashboard(db) -> dict[str, object]:
    now = datetime.now(timezone.utc)
    today = now.replace(hour=10, minute=0, second=0, microsecond=0)
    yesterday = today - timedelta(days=1)

    taberu = _entry(db, "1000000")
    neko = _entry(db, "1000010")
    taberu.jlpt = "N5"
    neko.jlpt = "N4"

    known = VocabItem(surface="食べる", normalized="たべる", entry_id=taberu.id, state="known")
    new = VocabItem(surface="猫", normalized="ねこ", entry_id=neko.id, state="new")
    unlinked = VocabItem(surface="unknown", normalized="unknown", state="seen")
    db.add_all([known, new, unlinked])
    db.flush()

    known_card = Card(vocab_item_id=known.id, due_at=now - timedelta(hours=1))
    new_card = Card(vocab_item_id=new.id, due_at=now + timedelta(days=1))
    db.add_all([known_card, new_card])
    db.flush()

    db.add_all(
        [
            Review(card_id=known_card.id, rating=4, reviewed_at=today),
            Review(card_id=known_card.id, rating=2, reviewed_at=yesterday),
            Review(card_id=new_card.id, rating=3, reviewed_at=today),
        ]
    )

    grammar = PracticeTest(
        source_id="grammar-1",
        level="N5",
        category="grammar",
        title="Grammar 1",
        slug="grammar-1",
        url="https://example.com/grammar-1",
        sequence=1,
        question_count=2,
    )
    db.add(grammar)
    db.flush()
    db.add_all(
        [
            PracticeAttempt(
                test_id=grammar.id,
                score=1,
                total=2,
                answers={"1": 1},
                completed_at=today,
            ),
            PracticeAttempt(
                test_id=grammar.id,
                score=2,
                total=2,
                answers={"1": 1, "2": 2},
                completed_at=yesterday,
            ),
        ]
    )
    db.commit()
    return {
        "known": known,
        "new": new,
        "known_card": known_card,
        "grammar": grammar,
    }


def test_summary_reconciles_reviews_and_practice(client, seeded):
    _seed_dashboard(seeded)

    response = client.get("/api/stats/summary")

    assert response.status_code == 200
    body = response.json()
    assert body["total_vocab"] == 3
    assert body["new_vocab"] == 1
    assert body["seen_vocab"] == 1
    assert body["known_vocab"] == 1
    assert body["total_cards"] == 2
    assert body["due_cards"] == 1
    assert body["total_reviews"] == 3
    assert body["reviews_today"] == 2
    assert body["accuracy_today"] == 100
    assert body["review_accuracy"] == 67
    assert body["study_streak"] == 2
    assert body["longest_streak"] == 2
    assert body["study_days"] == 2
    assert body["practice_attempts"] == 2
    assert body["practice_questions"] == 4
    assert body["practice_correct"] == 3
    assert body["practice_accuracy"] == 75
    assert body["jlpt_labeled"] == 2
    assert body["unlabeled_vocab"] == 1
    assert len(body["activity"]) == 30
    assert body["activity"][-1]["reviews"] == 2
    assert body["activity"][-1]["practice_attempts"] == 1
    assert body["activity"][-2]["reviews"] == 1
    assert body["activity"][-2]["practice_attempts"] == 1


def test_jlpt_stats_splits_levels_and_categories(client, seeded):
    _seed_dashboard(seeded)

    response = client.get("/api/stats/jlpt")

    assert response.status_code == 200
    body = response.json()
    levels = {row["level"]: row for row in body["levels"]}
    assert [row["level"] for row in body["levels"]] == ["N5", "N4", "N3", "N2", "N1"]

    assert levels["N5"]["dict_total"] == 1
    assert levels["N5"]["vocab_total"] == 1
    assert levels["N5"]["vocab_known"] == 1
    assert levels["N5"]["cards_total"] == 1
    assert levels["N5"]["cards_due"] == 1
    assert levels["N5"]["reviews_total"] == 2
    assert levels["N5"]["reviews_correct"] == 1
    assert levels["N5"]["review_accuracy"] == 50
    assert levels["N5"]["practice_tests"] == 1
    assert levels["N5"]["practice_attempts"] == 2
    assert levels["N5"]["practice_questions"] == 4
    assert levels["N5"]["practice_correct"] == 3
    assert levels["N5"]["practice_accuracy"] == 75

    assert levels["N4"]["vocab_total"] == 1
    assert levels["N4"]["vocab_new"] == 1
    assert levels["N4"]["cards_total"] == 1
    assert levels["N4"]["cards_due"] == 0
    assert levels["N4"]["reviews_total"] == 1
    assert levels["N4"]["reviews_correct"] == 1
    assert levels["N4"]["review_accuracy"] == 100
    assert levels["N4"]["practice_tests"] == 0

    assert levels["N3"]["vocab_total"] == 0
    assert levels["N3"]["practice_tests"] == 0

    categories = {row["category"]: row for row in body["categories"]}
    assert categories["grammar"]["tests"] == 1
    assert categories["grammar"]["attempts"] == 2
    assert categories["grammar"]["questions"] == 4
    assert categories["grammar"]["correct"] == 3
    assert categories["grammar"]["accuracy"] == 75
