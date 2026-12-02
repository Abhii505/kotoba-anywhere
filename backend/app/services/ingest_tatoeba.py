"""Import Tatoeba Japanese sentences and English translations into SQLite."""

from __future__ import annotations

import bz2
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, TextIO

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from ..models import Sentence, SentenceToken
from .tokenize import (
    build_entry_lookup,
    link_token,
    token_candidates,
    tokenize_japanese,
)

SOURCE = "tatoeba"
LICENSE = "CC BY 2.0 FR"
_BATCH_SIZE = 500


@contextmanager
def _open_text(path: Path) -> Iterator[TextIO]:
    if path.suffix == ".bz2":
        with bz2.open(path, "rt", encoding="utf-8", newline="") as handle:
            yield handle
    else:
        with path.open("r", encoding="utf-8", newline="") as handle:
            yield handle


def _iter_sentences(path: Path) -> Iterator[tuple[int, str, str]]:
    with _open_text(path) as handle:
        for line in handle:
            parts = line.rstrip("\r\n").split("\t", 2)
            if len(parts) != 3:
                continue
            try:
                sentence_id = int(parts[0])
            except ValueError:
                continue
            yield sentence_id, parts[1], parts[2]


def _iter_links(path: Path) -> Iterator[tuple[int, int]]:
    with _open_text(path) as handle:
        for line in handle:
            parts = line.rstrip("\r\n").split("\t", 1)
            if len(parts) != 2:
                continue
            try:
                yield int(parts[0]), int(parts[1])
            except ValueError:
                continue


def _load_japanese(
    path: Path, limit: int | None
) -> list[tuple[int, str]]:
    rows: list[tuple[int, str]] = []
    for sentence_id, lang, sentence_text in _iter_sentences(path):
        if lang != "jpn":
            continue
        rows.append((sentence_id, sentence_text))
        if limit and len(rows) >= limit:
            break
    return rows


def _load_links(path: Path, japanese_ids: set[int]) -> dict[int, list[int]]:
    links: dict[int, list[int]] = {}
    for japanese_id, translation_id in _iter_links(path):
        if japanese_id not in japanese_ids:
            continue
        bucket = links.setdefault(japanese_id, [])
        if translation_id not in bucket and len(bucket) < 3:
            bucket.append(translation_id)
    return links


def _load_translations(
    path: Path, translation_ids: set[int]
) -> dict[int, str]:
    translations: dict[int, str] = {}
    if not translation_ids:
        return translations
    for sentence_id, lang, sentence_text in _iter_sentences(path):
        if sentence_id in translation_ids:
            translations[sentence_id] = sentence_text
    return translations


def _upsert_sentence(
    db: Session,
    source_id: int,
    sentence_text: str,
    lang: str,
) -> Sentence:
    sentence = db.execute(
        select(Sentence).where(
            Sentence.source == SOURCE,
            Sentence.source_id == str(source_id),
        )
    ).scalar_one_or_none()
    if sentence is None:
        sentence = Sentence(
            source=SOURCE,
            source_id=str(source_id),
            text=sentence_text,
            lang=lang,
            license=LICENSE,
        )
        db.add(sentence)
        db.flush()
    else:
        sentence.text = sentence_text
        sentence.lang = lang
        sentence.license = LICENSE
    return sentence


def _remove_existing(db: Session) -> None:
    selection = "SELECT id FROM sentences WHERE source = :source"
    db.execute(
        text(
            "DELETE FROM sentence_links "
            f"WHERE sentence_id IN ({selection}) "
            f"OR translation_id IN ({selection})"
        ),
        {"source": SOURCE},
    )
    db.execute(
        text(
            "DELETE FROM sentence_tokens "
            f"WHERE sentence_id IN ({selection})"
        ),
        {"source": SOURCE},
    )
    db.execute(
        text("DELETE FROM sentences WHERE source = :source"),
        {"source": SOURCE},
    )
    db.commit()


def ingest_tatoeba(
    db: Session,
    sentences_path: Path,
    *,
    translations_path: Path | None = None,
    links_path: Path | None = None,
    limit: int | None = 5000,
    replace: bool = False,
) -> dict[str, int]:
    if not sentences_path.exists():
        raise FileNotFoundError(f"Missing Tatoeba sentences file: {sentences_path}")

    if replace:
        _remove_existing(db)

    japanese_rows = _load_japanese(sentences_path, limit)
    japanese_ids = {sentence_id for sentence_id, _ in japanese_rows}
    links = (
        _load_links(links_path, japanese_ids)
        if links_path is not None and links_path.exists()
        else {}
    )
    translation_ids = {
        translation_id
        for translation_ids_for_sentence in links.values()
        for translation_id in translation_ids_for_sentence
    }
    translations = (
        _load_translations(translations_path, translation_ids)
        if translations_path is not None and translations_path.exists()
        else {}
    )

    japanese_objects: list[tuple[Sentence, str]] = []
    for sentence_id, sentence_text in japanese_rows:
        japanese_objects.append(
            (_upsert_sentence(db, sentence_id, sentence_text, "jpn"), sentence_text)
        )

    translation_objects: dict[int, Sentence] = {}
    for translation_id in sorted(translation_ids & set(translations)):
        translation_objects[translation_id] = _upsert_sentence(
            db, translation_id, translations[translation_id], "eng"
        )
    db.flush()

    japanese_object_ids = [sentence.id for sentence, _ in japanese_objects]
    if japanese_object_ids:
        db.execute(
            delete(SentenceToken).where(
                SentenceToken.sentence_id.in_(japanese_object_ids)
            )
        )

    token_count = 0
    linked_token_count = 0
    for start in range(0, len(japanese_objects), _BATCH_SIZE):
        batch = japanese_objects[start : start + _BATCH_SIZE]
        tokenized = [
            (sentence, tokenize_japanese(sentence_text))
            for sentence, sentence_text in batch
        ]
        candidates: set[str] = set()
        for _, tokens in tokenized:
            for token in tokens:
                candidates.update(token_candidates(token))
        lookup = build_entry_lookup(db, candidates)

        for sentence, tokens in tokenized:
            for token in tokens:
                entry_id = link_token(token, lookup)
                if entry_id is not None:
                    linked_token_count += 1
                db.add(
                    SentenceToken(
                        sentence_id=sentence.id,
                        ord=token["ord"],
                        surface=token["surface"],
                        lemma=token["lemma"],
                        reading=token["reading"],
                        pos=token["pos"],
                        entry_id=entry_id,
                    )
                )
                token_count += 1
        db.flush()

    japanese_by_source = {
        sentence.source_id: sentence for sentence, _ in japanese_objects
    }
    link_count = 0
    for japanese_id, translation_ids_for_sentence in links.items():
        japanese = japanese_by_source.get(str(japanese_id))
        if japanese is None:
            continue
        for translation_id in translation_ids_for_sentence:
            translation = translation_objects.get(translation_id)
            if translation is None:
                continue
            db.execute(
                text(
                    "INSERT OR IGNORE INTO sentence_links"
                    "(sentence_id, translation_id) VALUES (:sentence_id, :translation_id)"
                ),
                {
                    "sentence_id": japanese.id,
                    "translation_id": translation.id,
                },
            )
            link_count += 1

    db.commit()
    return {
        "sentences": len(japanese_objects),
        "translations": len(translation_objects),
        "links": link_count,
        "tokens": token_count,
        "linked_tokens": linked_token_count,
    }
