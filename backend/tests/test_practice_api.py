"""Tests for the imported JLPT practice-test API."""

from __future__ import annotations

from app.models import PracticeAttempt, PracticeTest


def _seed(session) -> PracticeTest:
    test = PracticeTest(
        source="jtest4you",
        source_id="9001",
        level="N5",
        category="grammar",
        title="JLPT N5 – Grammar Exercise 01",
        slug="sample-grammar-01",
        url="https://example.test/sample-grammar-01/",
        sequence=1,
        question_count=2,
        blocks=[
            {"type": "text", "text": "Choose the correct particle."},
            {
                "type": "question",
                "number": 1,
                "prompt": "これは _______ です。",
                "options": [
                    {"value": 1, "text": "ほん"},
                    {"value": 2, "text": "つくえ"},
                    {"value": 3, "text": "いす"},
                    {"value": 4, "text": "かばん"},
                ],
                "answer": 2,
                "explanation": "Question 1: 2",
            },
            {
                "type": "question",
                "number": 2,
                "prompt": "あれは _______ です。",
                "options": [
                    {"value": 1, "text": "やま"},
                    {"value": 2, "text": "かわ"},
                    {"value": 3, "text": "うみ"},
                    {"value": 4, "text": "そら"},
                ],
                "answer": 3,
                "explanation": "Question 2: 3",
            },
        ],
        new_words=["机 (tsukue): desk"],
    )
    session.add(test)
    session.commit()
    session.refresh(test)
    return test


def test_list_and_detail_hide_answers(client, session):
    test = _seed(session)

    listing = client.get("/api/practice/tests")
    assert listing.status_code == 200
    body = listing.json()
    assert len(body) == 1
    assert body[0]["id"] == test.id
    assert body[0]["question_count"] == 2
    assert body[0]["attempt_count"] == 0

    detail = client.get(f"/api/practice/tests/{test.id}")
    assert detail.status_code == 200
    payload = detail.json()
    assert payload["title"] == test.title
    assert payload["new_words"] == ["机 (tsukue): desk"]
    questions = [block for block in payload["blocks"] if block["type"] == "question"]
    assert len(questions) == 2
    assert "answer" not in questions[0]
    assert "explanation" not in questions[0]


def test_submit_scores_and_records_attempt(client, session):
    test = _seed(session)

    response = client.post(
        f"/api/practice/tests/{test.id}/submit",
        json={"answers": {"1": 2, "2": 4}},
    )
    assert response.status_code == 200
    result = response.json()
    assert result["score"] == 1
    assert result["total"] == 2
    assert result["best_score"] == 1
    assert result["results"][0]["is_correct"] is True
    assert result["results"][1]["is_correct"] is False
    assert result["results"][1]["correct"] == 3
    assert result["results"][1]["selected"] == 4

    attempt = session.query(PracticeAttempt).one()
    assert attempt.test_id == test.id
    assert attempt.score == 1
    assert attempt.answers == {"1": 2, "2": 4}

    detail = client.get(f"/api/practice/tests/{test.id}").json()
    assert detail["attempt_count"] == 1
    assert detail["best_score"] == 1


def test_submit_unknown_test_returns_404(client):
    response = client.post(
        "/api/practice/tests/99999/submit",
        json={"answers": {"1": 1}},
    )
    assert response.status_code == 404
