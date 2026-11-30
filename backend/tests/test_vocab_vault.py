from __future__ import annotations


def test_upsert_preserves_notes_and_favorite(client, seeded):
    created = client.post(
        "/api/vocab",
        json={
            "surface": "猫",
            "state": "new",
            "notes": "my note",
            "favorite": True,
        },
    )
    assert created.status_code == 200, created.text
    assert created.json()["notes"] == "my note"

    updated = client.post("/api/vocab", json={"surface": "猫", "state": "known"})
    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert body["state"] == "known"
    assert body["notes"] == "my note"
    assert body["favorite"] is True

    items = client.get("/api/vocab").json()
    assert len(items) == 1


def test_collections_tags_and_filters(client, seeded):
    collection = client.post(
        "/api/collections", json={"name": "N5", "color": "#22c55e"}
    )
    assert collection.status_code == 200, collection.text
    collection_id = collection.json()["id"]
    assert client.post("/api/collections", json={"name": "n5"}).status_code == 409

    tag = client.post("/api/tags", json={"name": "food"})
    assert tag.status_code == 200, tag.text
    assert client.post("/api/tags", json={"name": "Food"}).status_code == 409

    item = client.post(
        "/api/vocab",
        json={
            "surface": "猫",
            "state": "seen",
            "collection_ids": [collection_id],
            "tags": ["food", "animals"],
        },
    )
    assert item.status_code == 200, item.text
    body = item.json()
    assert [entry["name"] for entry in body["collections"]] == ["N5"]
    assert [entry["name"] for entry in body["tags"]] == ["animals", "food"]

    assert len(client.get(f"/api/vocab?collection_id={collection_id}").json()) == 1
    assert len(client.get("/api/vocab?tag=food").json()) == 1
    assert len(client.get("/api/vocab?state=seen&favorite=false").json()) == 1
    assert len(client.get("/api/vocab?q=猫").json()) == 1
    assert client.get("/api/vocab?state=bad").status_code == 422

    cleared = client.patch(
        f"/api/vocab/{body['id']}", json={"collection_ids": [], "tags": []}
    )
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["collections"] == []
    assert cleared.json()["tags"] == []

    assert client.delete(f"/api/collections/{collection_id}").status_code == 204
    tag_id = tag.json()["id"]
    assert client.delete(f"/api/tags/{tag_id}").status_code == 204


def test_export_import_roundtrip(client, seeded):
    collection = client.post("/api/collections", json={"name": "Favorites"})
    collection_id = collection.json()["id"]
    item = client.post(
        "/api/vocab",
        json={
            "surface": "猫",
            "state": "known",
            "notes": "keep me",
            "favorite": True,
            "collection_ids": [collection_id],
            "tags": ["animal"],
        },
    )
    assert item.status_code == 200, item.text

    exported = client.get("/api/vocab/export").json()
    assert exported["version"] == 3
    assert exported["collections"][0]["name"] == "Favorites"
    assert exported["items"][0]["collections"] == ["Favorites"]
    assert exported["items"][0]["tags"] == ["animal"]

    client.delete(f"/api/vocab/{item.json()['id']}")
    client.delete(f"/api/collections/{collection_id}")

    imported = client.post("/api/vocab/import", json=exported)
    assert imported.status_code == 200, imported.text
    assert imported.json()["created"] == 1
    assert imported.json()["updated"] == 0

    items = client.get("/api/vocab").json()
    assert len(items) == 1
    restored = items[0]
    assert restored["surface"] == "猫"
    assert restored["notes"] == "keep me"
    assert restored["favorite"] is True
    assert [entry["name"] for entry in restored["collections"]] == ["Favorites"]
    assert [entry["name"] for entry in restored["tags"]] == ["animal"]

    again = client.post("/api/vocab/import", json=exported)
    assert again.status_code == 200, again.text
    assert again.json()["created"] == 0
    assert again.json()["updated"] == 1


def test_create_validation_and_delete(client, seeded):
    assert (
        client.post("/api/vocab", json={"surface": "猫", "state": "bad"}).status_code
        == 422
    )
    assert (
        client.post(
            "/api/vocab", json={"surface": "猫", "collection_ids": [9999]}
        ).status_code
        == 404
    )

    item = client.post("/api/vocab", json={"surface": "食べる"})
    assert item.status_code == 200, item.text
    item_id = item.json()["id"]
    assert client.get(f"/api/vocab/{item_id}").status_code == 200
    assert client.delete(f"/api/vocab/{item_id}").status_code == 204
    assert client.get(f"/api/vocab/{item_id}").status_code == 404
    assert client.patch("/api/vocab/9999", json={"state": "seen"}).status_code == 404

    assert client.post("/api/vocab", json={"surface": "猫"}).status_code == 200
    assert client.delete("/api/vocab").status_code == 204
    assert client.get("/api/vocab").json() == []
