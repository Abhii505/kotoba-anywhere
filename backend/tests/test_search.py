from __future__ import annotations


def _search(client, query, **params):
    response = client.get("/api/dict/search", params={"q": query, **params})
    assert response.status_code == 200, response.text
    return response.json()


def test_search_by_kanji(client, seeded):
    data = _search(client, "食べる")
    assert data["results"][0]["source_id"] == "1000000"
    assert "to eat" in data["results"][0]["meanings"]


def test_search_by_hiragana(client, seeded):
    data = _search(client, "たべる")
    assert data["results"][0]["source_id"] == "1000000"


def test_search_by_romaji(client, seeded):
    data = _search(client, "taberu")
    assert data["results"][0]["source_id"] == "1000000"


def test_search_romaji_neko(client, seeded):
    data = _search(client, "neko")
    assert data["results"][0]["source_id"] == "1000010"


def test_search_normalizes_katakana(client, seeded):
    data = _search(client, "ネコ")
    assert data["results"][0]["source_id"] == "1000010"


def test_search_english_gloss(client, seeded):
    data = _search(client, "eat")
    assert data["results"][0]["source_id"] == "1000000"


def test_search_japanese_prefix(client, seeded):
    data = _search(client, "日本")
    ids = [entry["source_id"] for entry in data["results"]]
    assert ids[0] == "1000020"
    assert "1000030" in ids


def test_search_japanese_substring(client, seeded):
    data = _search(client, "語学校")
    assert data["results"][0]["source_id"] == "1000030"


def test_search_empty_result(client, seeded):
    data = _search(client, "zzzzzz")
    assert data["results"] == []


def test_search_requires_query(client, seeded):
    response = client.get("/api/dict/search")
    assert response.status_code == 422


def test_get_entry(client, seeded):
    data = _search(client, "猫")
    entry_id = data["results"][0]["id"]
    response = client.get(f"/api/dict/entries/{entry_id}")
    assert response.status_code == 200
    payload = response.json()
    assert payload["source_id"] == "1000010"
    assert payload["forms"]
    assert payload["readings"] == ["ねこ"]


def test_get_missing_entry(client, seeded):
    response = client.get("/api/dict/entries/999999")
    assert response.status_code == 404
