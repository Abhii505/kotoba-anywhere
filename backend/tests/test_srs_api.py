from __future__ import annotations


def _vocab(client, surface: str) -> int:
    response = client.post("/api/vocab", json={"surface": surface, "state": "seen"})
    assert response.status_code == 200, response.text
    return response.json()["id"]


def test_card_queue_review_stats_and_settings(client, seeded):
    vocab_id = _vocab(client, "猫")

    created = client.post("/api/srs/cards", json={"vocab_item_id": vocab_id})
    assert created.status_code == 200, created.text
    card = created.json()
    assert card["format"] == "recall"
    assert card["surface"] == "猫"
    assert card["reading"] == "ねこ"
    assert card["meanings"] == ["cat"]
    assert card["interval_days"] == 0

    duplicate = client.post("/api/srs/cards", json={"vocab_item_id": vocab_id})
    assert duplicate.json()["id"] == card["id"]

    queue = client.get("/api/srs/queue").json()
    assert [entry["id"] for entry in queue] == [card["id"]]

    reviewed = client.post(
        f"/api/srs/cards/{card['id']}/review", json={"rating": 3}
    )
    assert reviewed.status_code == 200, reviewed.text
    body = reviewed.json()
    assert body["rating"] == 3
    assert body["prev_interval"] == 0
    assert body["next_interval"] == 1
    assert body["card"]["reps"] == 1
    assert body["card"]["interval_days"] == 1

    assert client.get("/api/srs/queue").json() == []
    history = client.get("/api/srs/reviews").json()
    assert len(history) == 1
    assert history[0]["card"]["surface"] == "猫"

    stats = client.get("/api/srs/stats").json()
    assert stats["total_cards"] == 1
    assert stats["due_count"] == 0
    assert stats["reviewed_today"] == 1
    assert stats["accuracy_today"] == 100

    settings = client.put("/api/srs/settings", json={"daily_target": 5})
    assert settings.status_code == 200, settings.text
    assert client.get("/api/srs/settings").json()["daily_target"] == 5
    assert client.get("/api/srs/stats").json()["daily_target"] == 5


def test_again_suspend_bulk_and_delete(client, seeded):
    cat_id = _vocab(client, "猫")
    food_id = _vocab(client, "食べる")
    card = client.post("/api/srs/cards", json={"vocab_item_id": cat_id}).json()

    failed = client.post(f"/api/srs/cards/{card['id']}/review", json={"rating": 1})
    assert failed.status_code == 200, failed.text
    assert failed.json()["card"]["lapses"] == 1
    assert failed.json()["next_interval"] == 0
    assert failed.json()["card"]["reps"] == 0

    bulk = client.post("/api/srs/cards/from-vault")
    assert bulk.status_code == 200, bulk.text
    assert bulk.json() == {"created": 1, "existing": 1, "total": 2}

    cards = client.get("/api/srs/cards").json()
    food_card = next(entry for entry in cards if entry["vocab_item_id"] == food_id)
    assert food_card["surface"] == "食べる"

    suspended = client.patch(
        f"/api/srs/cards/{food_card['id']}", json={"suspended": True}
    )
    assert suspended.status_code == 200, suspended.text
    assert suspended.json()["suspended"] is True
    assert all(
        entry["id"] != food_card["id"] for entry in client.get("/api/srs/queue").json()
    )
    assert len(client.get("/api/srs/cards?suspended=true").json()) == 1

    resumed = client.patch(
        f"/api/srs/cards/{food_card['id']}", json={"suspended": False}
    )
    assert resumed.json()["suspended"] is False

    assert client.delete(f"/api/srs/cards/{food_card['id']}").status_code == 204
    assert client.get(f"/api/srs/cards/{food_card['id']}").status_code == 404


def test_srs_validation(client, seeded):
    assert (
        client.post("/api/srs/cards", json={"vocab_item_id": 9999}).status_code == 404
    )

    vocab_id = _vocab(client, "猫")
    card = client.post("/api/srs/cards", json={"vocab_item_id": vocab_id}).json()
    assert (
        client.post(
            f"/api/srs/cards/{card['id']}/review", json={"rating": 5}
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/srs/cards", json={"vocab_item_id": vocab_id, "format": "nope"}
        ).status_code
        == 422
    )
    assert client.get("/api/srs/cards/9999").status_code == 404
    assert client.patch("/api/srs/cards/9999", json={"suspended": True}).status_code == 404
