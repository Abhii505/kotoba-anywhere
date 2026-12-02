"""Tests for Tatoeba sentence ingestion and the sentence laboratory API."""

from __future__ import annotations

from pathlib import Path

from app.models import DictEntry, EntryForm, Gloss, Sentence, SentenceToken, Sense, VocabItem
from app.services.ingest_tatoeba import ingest_tatoeba
from app.services.normalize import normalize
from app.services.tokenize import tokenize_japanese


def _write_tatoeba_files(tmp_path: Path) -> tuple[Path, Path, Path]:
    sentences = tmp_path / "jpn_sentences.tsv"
    translations = tmp_path / "eng_sentences.tsv"
    links = tmp_path / "jpn-eng_links.tsv"
    sentences.write_text(
        "1\tjpn\t私は猫が好きです。\n"
        "2\tjpn\t食べる。\n",
        encoding="utf-8",
    )
    translations.write_text(
        "10\teng\tI like cats.\n"
        "11\teng\tI eat.\n",
        encoding="utf-8",
    )
    links.write_text("1\t10\n2\t11\n", encoding="utf-8")
    return sentences, translations, links


def _add_entry(
    db,
    source_id: str,
    kanji: str,
    reading: str,
    glosses: list[str],
    pos: list[str],
    common_rank: int = 999,
) -> DictEntry:
    entry = DictEntry(
        source="jmdict",
        source_id=source_id,
        is_common=True,
        common_rank=common_rank,
    )
    db.add(entry)
    db.flush()
    db.add(
        EntryForm(
            entry_id=entry.id,
            text=kanji,
            reading=None,
            kind="kanji",
            is_primary=True,
            normalized=normalize(kanji),
            reading_norm=None,
        )
    )
    db.add(
        EntryForm(
            entry_id=entry.id,
            text=reading,
            reading=reading,
            kind="kana",
            is_primary=True,
            normalized=normalize(reading),
            reading_norm=normalize(reading),
        )
    )
    sense = Sense(entry_id=entry.id, ord=1, pos=pos, misc=[], xref=[])
    db.add(sense)
    db.flush()
    for index, text in enumerate(glosses, start=1):
        db.add(Gloss(sense_id=sense.id, ord=index, lang="eng", text=text))
    return entry


def test_tokenizer_returns_lemmas_and_readings():
    tokens = tokenize_japanese("私は猫が好きです。")
    cat = next(token for token in tokens if token["surface"] == "猫")
    assert cat["lemma"] == "猫"
    assert cat["reading"] == "ねこ"
    assert cat["pos"].startswith("名詞")


def test_tatoeba_ingest_links_tokens_and_translations(seeded, tmp_path):
    sentences, translations, links = _write_tatoeba_files(tmp_path)

    result = ingest_tatoeba(
        seeded,
        sentences,
        translations_path=translations,
        links_path=links,
        limit=None,
        replace=True,
    )

    assert result["sentences"] == 2
    assert result["translations"] == 2
    assert result["links"] == 2
    assert result["tokens"] > 0
    assert result["linked_tokens"] > 0

    sentence = seeded.query(Sentence).filter_by(source_id="1").one()
    cat = (
        seeded.query(SentenceToken)
        .filter_by(sentence_id=sentence.id, surface="猫")
        .one()
    )
    assert cat.entry_id is not None


def test_linker_uses_dictionary_pos_and_skips_particles(seeded, client, tmp_path):
    _add_entry(
        seeded,
        "2000000",
        "君",
        "きみ",
        ["you"],
        ["pronoun"],
        common_rank=99,
    )
    _add_entry(
        seeded,
        "2000010",
        "気味",
        "きみ",
        ["feeling"],
        ["noun (common) (futsuumeishi)"],
        common_rank=8,
    )
    seeded.commit()

    sentences = tmp_path / "jpn_sentences.tsv"
    translations = tmp_path / "eng_sentences.tsv"
    links = tmp_path / "jpn-eng_links.tsv"
    sentences.write_text("3\tjpn\tきみに。\n", encoding="utf-8")
    translations.write_text("12\teng\tTo you.\n", encoding="utf-8")
    links.write_text("3\t12\n", encoding="utf-8")
    ingest_tatoeba(
        seeded,
        sentences,
        translations_path=translations,
        links_path=links,
        limit=None,
        replace=True,
    )

    listing = client.get("/api/sentences").json()
    detail = client.get(f"/api/sentences/{listing['results'][0]['id']}").json()
    tokens = {token["surface"]: token for token in detail["tokens"]}
    assert "君" in tokens["きみ"]["entry"]["forms"]
    assert tokens["に"]["entry_id"] is None


def test_sentence_api_search_detail_and_extract(seeded, client, tmp_path):
    sentences, translations, links = _write_tatoeba_files(tmp_path)
    ingest_tatoeba(
        seeded,
        sentences,
        translations_path=translations,
        links_path=links,
        limit=None,
        replace=True,
    )

    listing = client.get("/api/sentences", params={"q": "猫"})
    assert listing.status_code == 200
    body = listing.json()
    assert body["total"] == 1
    summary = body["results"][0]
    assert summary["text"] == "私は猫が好きです。"
    assert summary["translation"] == "I like cats."
    assert summary["linked_count"] > 0

    detail = client.get(f"/api/sentences/{summary['id']}")
    assert detail.status_code == 200
    payload = detail.json()
    assert payload["translations"][0]["text"] == "I like cats."
    cat = next(token for token in payload["tokens"] if token["surface"] == "猫")
    assert cat["entry"]["meanings"] == ["cat"]

    by_translation = client.get("/api/sentences", params={"q": "cats"})
    assert by_translation.status_code == 200
    assert by_translation.json()["total"] == 1

    extracted = client.post(f"/api/sentences/{summary['id']}/extract", json={})
    assert extracted.status_code == 200
    result = extracted.json()
    assert result["added"] == 1
    assert result["words"] == ["猫"]
    assert seeded.query(VocabItem).filter_by(surface="猫").one().entry_id is not None


def test_sentence_detail_404(client):
    response = client.get("/api/sentences/99999")
    assert response.status_code == 404
