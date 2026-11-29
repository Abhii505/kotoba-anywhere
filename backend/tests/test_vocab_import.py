from __future__ import annotations


def test_import_legacy_idempotent(client, seeded):
    payload = {
        "vocabStatuses": {"猫": "known", "未知語": "seen", "bad": "nope"},
        "dictCache": {"猫": {"reading": "ねこ", "meanings": ["cat"]}},
    }

    first = client.post("/api/vocab/import/legacy", json=payload)
    assert first.status_code == 200, first.text
    assert first.json() == {
        "imported": 3,
        "linked": 1,
        "unlinked": 2,
        "skipped": 1,
    }

    second = client.post("/api/vocab/import/legacy", json=payload)
    assert second.status_code == 200
    assert second.json() == {
        "imported": 3,
        "linked": 1,
        "unlinked": 2,
        "skipped": 1,
    }

    items = client.get("/api/vocab").json()
    assert len(items) == 3
    cat = next(item for item in items if item["surface"] == "猫")
    assert cat["state"] == "known"
    assert cat["entry_id"] is not None


def test_export_and_patch(client, seeded):
    client.post(
        "/api/vocab/import/legacy",
        json={"vocabStatuses": {"猫": "known"}, "dictCache": {}},
    )
    items = client.get("/api/vocab").json()
    item_id = items[0]["id"]

    exported = client.get("/api/vocab/export")
    assert exported.status_code == 200
    body = exported.json()
    assert body["version"] == 2
    assert len(body["items"]) == 1

    patched = client.patch(f"/api/vocab/{item_id}", json={"state": "seen", "favorite": True})
    assert patched.status_code == 200
    assert patched.json()["state"] == "seen"
    assert patched.json()["favorite"] is True

    invalid = client.patch(f"/api/vocab/{item_id}", json={"state": "wrong"})
    assert invalid.status_code == 422

    missing = client.patch("/api/vocab/999999", json={"state": "seen"})
    assert missing.status_code == 404
