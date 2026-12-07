from __future__ import annotations

from datetime import datetime, timezone

from app.models import (
    Card,
    DictEntry,
    PracticeTest,
    Sentence,
    SentenceLink,
    SentenceToken,
    VocabItem,
)


def _mark_entry(db, source_id: str, jlpt: str) -> DictEntry:
    entry = db.query(DictEntry).filter(DictEntry.source_id == source_id).one()
    entry.jlpt = jlpt
    db.commit()
    return entry


def _add_vocab(db, entry: DictEntry, state: str = "known") -> VocabItem:
    item = VocabItem(
        surface="食べる",
        normalized="食べる",
        entry_id=entry.id,
        state=state,
    )
    db.add(item)
    db.flush()
    db.add(Card(vocab_item_id=item.id, due_at=datetime(2020, 1, 1, tzinfo=timezone.utc)))
    db.commit()
    return item


def _add_practice(db, level: str = "N5", category: str = "grammar", sequence: int = 1) -> PracticeTest:
    test = PracticeTest(
        source="test",
        source_id=f"{level}-{category}-{sequence}",
        level=level,
        category=category,
        title=f"{level} {category} {sequence}",
        slug=f"{level}-{category}-{sequence}",
        url="https://example.test/test",
        sequence=sequence,
        question_count=2,
        blocks=[],
        new_words=[],
    )
    db.add(test)
    db.commit()
    return test


def _add_sentence(db, entry: DictEntry) -> Sentence:
    japanese = Sentence(
        source="tatoeba",
        source_id="jpn-1",
        text="食べる。",
        lang="jpn",
        license="CC BY 2.0 FR",
    )
    english = Sentence(
        source="tatoeba",
        source_id="eng-1",
        text="I eat.",
        lang="eng",
        license="CC BY 2.0 FR",
    )
    db.add_all([japanese, english])
    db.flush()
    db.add(SentenceLink(sentence_id=japanese.id, translation_id=english.id))
    db.add(
        SentenceToken(
            sentence_id=japanese.id,
            ord=1,
            surface="食べる",
            lemma="食べる",
            entry_id=entry.id,
        )
    )
    db.commit()
    return japanese


def test_roadmap_lists_levels_and_explicit_gaps(client, seeded, session):
    entry = _mark_entry(session, "1000000", "N5")
    _add_vocab(session, entry)
    _add_practice(session, "N5", "grammar")
    _add_sentence(session, entry)

    response = client.get("/api/roadmap")
    assert response.status_code == 200
    levels = response.json()
    assert [row["level"] for row in levels] == ["N5", "N4", "N3", "N2"]

    n5 = levels[0]
    assert n5["content_status"] == "partial"
    assert n5["active"] is True
    by_skill = {row["skill"]: row for row in n5["skills"]}
    assert by_skill["vocabulary"]["available_count"] == 1
    assert by_skill["grammar"]["availability"] == "practice_only"
    assert by_skill["reading"]["availability"] == "missing"
    assert by_skill["sentences"]["available_count"] == 1

    n4 = levels[1]
    assert n4["content_status"] == "gap"
    assert "Vocabulary" in n4["gaps"]
    assert "Grammar" in n4["gaps"]


def test_plan_and_today(client, seeded, session):
    entry = _mark_entry(session, "1000000", "N5")
    _add_vocab(session, entry)
    _add_practice(session, "N5", "grammar")
    _add_sentence(session, entry)

    response = client.put(
        "/api/roadmap/plan",
        json={
            "active_level": "N4",
            "daily_minutes": 30,
            "target_date": "2027-07-01",
        },
    )
    assert response.status_code == 200
    plan = response.json()
    assert plan == {
        "active_level": "N4",
        "daily_minutes": 30,
        "target_date": "2027-07-01",
        "onboarded": True,
    }

    today = client.get("/api/roadmap/today")
    assert today.status_code == 200
    body = today.json()
    assert body["date"] == datetime.now(timezone.utc).date().isoformat()
    assert body["next_level"] == "N3"
    tasks = {row["key"]: row for row in body["tasks"]}
    assert tasks["practice"]["status"] == "gap"
    assert tasks["vocabulary"]["status"] == "gap"
    assert tasks["review"]["status"] == "done"

    invalid = client.put("/api/roadmap/plan", json={"active_level": "N1"})
    assert invalid.status_code == 422


def test_level_progress_checkin_and_reset(client, seeded, session):
    entry = _mark_entry(session, "1000000", "N5")
    _add_sentence(session, entry)

    response = client.patch(
        "/api/roadmap/progress",
        json={
            "level": "N5",
            "skill": "sentences",
            "item_key": "2026-12-07",
            "note": "Mined one sentence",
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "completed"

    level = client.get("/api/roadmap/levels/N5")
    assert level.status_code == 200
    sentence_skill = {
        row["skill"]: row for row in level.json()["skills"]
    }["sentences"]
    assert sentence_skill["progress_percent"] == 5

    reset = client.patch(
        "/api/roadmap/progress",
        json={
            "level": "N5",
            "skill": "sentences",
            "item_key": "2026-12-07",
            "status": "reset",
        },
    )
    assert reset.status_code == 200
    assert reset.json()["status"] == "reset"

    missing = client.get("/api/roadmap/levels/N1")
    assert missing.status_code == 404
