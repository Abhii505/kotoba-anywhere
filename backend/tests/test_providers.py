from __future__ import annotations

from app.services.providers import jotoba


def _jotoba_word_payload() -> dict:
    return {
        "content": {
            "words": [
                {
                    "sequence": 1467640,
                    "is_common": True,
                    "furigana": "[猫|ねこ]",
                    "reading": "[猫|ねこ]",
                    "jlpt_lvl": 5,
                    "senses": [
                        {
                            "glosses": ["cat (esp. the domestic cat)"],
                            "part_of_speech": [{"Noun": []}],
                        }
                    ],
                    "accents": [{"parts": [{"part": "ね", "high": True}], "pos": [1]}],
                }
            ],
        },
        "pages": 22,
        "current_page": 1,
    }


def _jisho_word_payload() -> dict:
    return {
        "meta": {"status": 200},
        "data": [
            {
                "slug": "猫",
                "is_common": True,
                "tags": ["wanikani6"],
                "jlpt": ["jlpt-n5"],
                "japanese": [{"word": "猫", "reading": "ねこ"}],
                "senses": [
                    {
                        "english_definitions": ["cat"],
                        "parts_of_speech": ["Noun"],
                        "tags": [],
                        "see_also": [],
                    }
                ],
            }
        ],
    }


def test_provider_status_lists_adapters(client):
    response = client.get("/api/providers")
    assert response.status_code == 200
    data = response.json()
    names = {item["name"] for item in data}
    assert names == {"jotoba", "jisho"}
    jotoba_status = next(item for item in data if item["name"] == "jotoba")
    assert "word" in jotoba_status["capabilities"]
    assert "kanji" in jotoba_status["capabilities"]


def test_jotoba_word_lookup_is_cached(client, monkeypatch):
    calls = {"count": 0}

    def fake_fetch_json(*_args, **_kwargs):
        calls["count"] += 1
        return _jotoba_word_payload()

    monkeypatch.setenv("KOTOBA_PROVIDER_JOTOBA_ENABLED", "1")
    monkeypatch.setattr(jotoba, "fetch_json", fake_fetch_json)

    first = client.get(
        "/api/providers/word",
        params={"q": "猫", "provider": "jotoba", "limit": 5},
    )
    assert first.status_code == 200
    payload = first.json()
    assert payload["provider"] == "jotoba"
    assert payload["cached"] is False
    assert payload["words"][0]["text"] == "猫"
    assert payload["words"][0]["reading"] == "ねこ"
    assert payload["words"][0]["jlpt"] == "N5"
    assert payload["words"][0]["meanings"] == ["cat (esp. the domestic cat)"]

    second = client.get(
        "/api/providers/word",
        params={"q": "猫", "provider": "jotoba", "limit": 5},
    )
    assert second.status_code == 200
    assert second.json()["cached"] is True
    assert calls["count"] == 1

    status = client.get("/api/providers").json()
    jotoba_status = next(item for item in status if item["name"] == "jotoba")
    assert jotoba_status["cache_entries"] >= 1


def test_jisho_word_lookup_parses_response(client, monkeypatch):
    def fake_fetch_json(*_args, **_kwargs):
        return _jisho_word_payload()

    monkeypatch.setenv("KOTOBA_PROVIDER_JISHO_ENABLED", "1")
    monkeypatch.setattr("app.services.providers.jisho.fetch_json", fake_fetch_json)

    response = client.get(
        "/api/providers/word",
        params={"q": "猫", "provider": "jisho", "limit": 5},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["words"][0]["text"] == "猫"
    assert payload["words"][0]["reading"] == "ねこ"
    assert payload["words"][0]["jlpt"] == "N5"
    assert payload["words"][0]["meanings"] == ["cat"]


def test_disabled_provider_returns_409(client, monkeypatch):
    monkeypatch.setenv("KOTOBA_PROVIDER_JISHO_ENABLED", "0")
    response = client.get(
        "/api/providers/word",
        params={"q": "猫", "provider": "jisho"},
    )
    assert response.status_code == 409


def test_unsupported_kanji_provider_returns_400(client):
    response = client.get(
        "/api/providers/kanji/猫",
        params={"provider": "jisho"},
    )
    assert response.status_code == 400


def test_unknown_provider_returns_400(client):
    response = client.get(
        "/api/providers/word",
        params={"q": "猫", "provider": "missing"},
    )
    assert response.status_code == 400


def test_clear_provider_cache(client, monkeypatch):
    def fake_fetch_json(*_args, **_kwargs):
        return _jotoba_word_payload()

    monkeypatch.setenv("KOTOBA_PROVIDER_JOTOBA_ENABLED", "1")
    monkeypatch.setattr(jotoba, "fetch_json", fake_fetch_json)
    client.get(
        "/api/providers/word",
        params={"q": "猫", "provider": "jotoba", "limit": 5},
    )

    response = client.delete("/api/providers/cache")
    assert response.status_code == 200
    assert response.json()["cleared"] >= 1
    status = client.get("/api/providers").json()
    jotoba_status = next(item for item in status if item["name"] == "jotoba")
    assert jotoba_status["cache_entries"] == 0
