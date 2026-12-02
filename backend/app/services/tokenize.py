"""Japanese tokenization and dictionary-form linking."""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from sudachipy import dictionary, tokenizer as sudachi_tokenizer

from ..models import DictEntry, EntryForm, Sense
from .normalize import normalize, to_hiragana

CONTENT_POS = {
    "名詞",
    "代名詞",
    "動詞",
    "形容詞",
    "形状詞",
    "副詞",
    "連体詞",
    "接続詞",
    "感動詞",
}
_UNLINKABLE_POS = {"助詞", "助動詞", "補助記号", "空白"}
_LOOKUP_CHUNK = 400


@lru_cache(maxsize=1)
def _tokenizer() -> Any:
    return dictionary.Dictionary().tokenizer()


def tokenize_japanese(text: str) -> list[dict[str, Any]]:
    tokens: list[dict[str, Any]] = []
    for index, morpheme in enumerate(
        _tokenizer().tokenize(text, sudachi_tokenizer.Tokenizer.SplitMode.C)
    ):
        pos_parts = [part for part in morpheme.part_of_speech()[:2] if part != "*"]
        lemma = morpheme.dictionary_form()
        reading = morpheme.reading_form()
        tokens.append(
            {
                "ord": index,
                "surface": morpheme.surface(),
                "lemma": None if lemma in ("", "*") else lemma,
                "reading": None if reading in ("", "*") else to_hiragana(reading),
                "pos": "/".join(pos_parts) or None,
            }
        )
    return tokens


def is_content_token(token: dict[str, Any]) -> bool:
    pos = token.get("pos")
    if not pos:
        return False
    return pos.split("/", 1)[0] in CONTENT_POS


def token_candidates(token: dict[str, Any]) -> list[str]:
    values = [token.get("surface"), token.get("lemma"), token.get("reading")]
    candidates: list[str] = []
    for value in values:
        normalized = normalize(value)
        if normalized and normalized not in candidates:
            candidates.append(normalized)
    return candidates


def dictionary_pos_matches(token_pos: str | None, sense_pos: list[str]) -> bool:
    if not token_pos or not sense_pos:
        return False
    primary = token_pos.split("/", 1)[0]
    joined = " ".join(sense_pos).lower()
    if primary == "名詞":
        if "数詞" in token_pos:
            return "numeric" in joined or "counter" in joined
        return "noun" in joined or "expressions" in joined or "counter" in joined
    if primary == "代名詞":
        return "pronoun" in joined
    if primary == "動詞":
        return "verb" in joined
    if primary == "形容詞":
        return (
            "adjective (keiyoushi)" in joined
            or "'ku' adjective" in joined
            or "'shiku' adjective" in joined
        )
    if primary == "形状詞":
        return "adjectival nouns" in joined or "quasi-adjectives" in joined
    if primary == "副詞":
        return "adverb" in joined
    if primary == "連体詞":
        return "pre-noun adjectival" in joined or "prenominal" in joined
    if primary == "接続詞":
        return "conjunction" in joined
    if primary == "感動詞":
        return "interjection" in joined
    if primary == "助動詞":
        return "auxiliary" in joined or "copula" in joined
    if primary == "接頭辞":
        return "prefix" in joined
    if primary == "接尾辞":
        return "suffix" in joined
    return False


def build_entry_lookup(
    db: Session, candidates: set[str]
) -> dict[str, list[tuple[int, int, bool, bool, tuple[str, ...]]]]:
    values = sorted(value for value in candidates if value)
    lookup: dict[
        str, list[tuple[int, int, bool, bool, tuple[str, ...]]]
    ] = defaultdict(list)
    for start in range(0, len(values), _LOOKUP_CHUNK):
        chunk = values[start : start + _LOOKUP_CHUNK]
        rows = db.execute(
            select(
                EntryForm.normalized,
                EntryForm.reading_norm,
                EntryForm.is_primary,
                EntryForm.entry_id,
                DictEntry.common_rank,
            )
            .join(DictEntry, DictEntry.id == EntryForm.entry_id)
            .where(
                or_(
                    EntryForm.normalized.in_(chunk),
                    EntryForm.reading_norm.in_(chunk),
                )
            )
        ).all()
        entry_ids = {int(row.entry_id) for row in rows}
        sense_pos: dict[int, set[str]] = defaultdict(set)
        if entry_ids:
            sense_rows = db.execute(
                select(Sense.entry_id, Sense.pos).where(Sense.entry_id.in_(entry_ids))
            ).all()
            for entry_id, pos in sense_rows:
                sense_pos[int(entry_id)].update(pos or [])
        for normalized, reading_norm, is_primary, entry_id, common_rank in rows:
            tags = tuple(sorted(sense_pos.get(int(entry_id), set())))
            for candidate, form_match in ((normalized, True), (reading_norm, False)):
                if candidate not in candidates:
                    continue
                lookup[candidate].append(
                    (
                        int(entry_id),
                        int(common_rank or 999999),
                        bool(is_primary),
                        form_match,
                        tags,
                    )
                )

    return dict(lookup)


def link_token(
    token: dict[str, Any],
    lookup: dict[str, list[tuple[int, int, bool, bool, tuple[str, ...]]]],
) -> int | None:
    pos = token.get("pos")
    if not pos or pos.split("/", 1)[0] in _UNLINKABLE_POS:
        return None

    best: tuple[tuple[int, int, int, int, int, int], int] | None = None
    for candidate_index, candidate in enumerate(token_candidates(token)):
        for entry_id, common_rank, is_primary, form_match, tags in lookup.get(
            candidate, []
        ):
            rank = (
                0 if dictionary_pos_matches(pos, list(tags)) else 1,
                candidate_index,
                0 if form_match else 1,
                0 if is_primary else 1,
                common_rank,
                entry_id,
            )
            if best is None or rank < best[0]:
                best = (rank, entry_id)
    return best[1] if best else None
