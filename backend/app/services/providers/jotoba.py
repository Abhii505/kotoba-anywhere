"""Jotoba enrichment adapter.

Jotoba is a public Japanese dictionary API. It is optional enrichment only: the
local JMdict database remains the source of truth for core search.
"""

from __future__ import annotations

import re
from typing import Any

from .base import (
    ProviderDisabled,
    ProviderInfo,
    ProviderKanji,
    ProviderWord,
    env_enabled,
    env_int,
    unique,
)
from .http import fetch_json

BASE_URL = "https://jotoba.de"
WORD_PATH = "/api/app/words"
KANJI_PATH = "/api/app/kanji"
ATTRIBUTION = "Jotoba (jotoba.de); data inherits EDRDG, Tatoeba, KanjiVG and other upstream licences."
LICENSE = "Jotoba application AGPL-3.0; upstream provider data under its own terms."
FURIGANA_RE = re.compile(r"\[([^\]|]+)\|([^\]]+)\]")


def _parse_level(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, int):
        return f"N{value}" if 1 <= value <= 5 else None
    text = str(value).strip().upper()
    if text.startswith("N") and text[1:].isdigit():
        return text
    if text.isdigit() and 1 <= int(text) <= 5:
        return f"N{int(text)}"
    return None


def _pos_label(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        parts: list[str] = []
        for key, item in value.items():
            if isinstance(item, list):
                parts.extend(str(entry) for entry in item if entry)
            elif item is not None:
                parts.append(str(item))
            else:
                parts.append(str(key))
        return ", ".join(unique(parts)) or str(value)
    return str(value)


def _parse_furigana(text: str) -> tuple[str | None, str | None]:
    match = FURIGANA_RE.search(text or "")
    if match:
        return match.group(1), match.group(2).split("|")[-1]
    return None, None


class JotobaProvider:
    name = "jotoba"
    label = "Jotoba"
    capabilities = ("word", "kanji")
    base_url = BASE_URL
    attribution = ATTRIBUTION
    license = LICENSE

    @property
    def enabled(self) -> bool:
        return env_enabled("KOTOBA_PROVIDER_JOTOBA_ENABLED", True)

    @property
    def cache_ttl_seconds(self) -> int:
        return env_int("KOTOBA_PROVIDER_JOTOBA_TTL", 86400, 60, 604800)

    def info(self) -> ProviderInfo:
        return ProviderInfo(
            name=self.name,
            label=self.label,
            enabled=self.enabled,
            capabilities=self.capabilities,
            attribution=self.attribution,
            license=self.license,
            base_url=self.base_url,
            cache_ttl_seconds=self.cache_ttl_seconds,
            notes="Word and kanji enrichment only; never required for local search.",
        )

    def _settings(self, limit: int) -> dict[str, Any]:
        return {
            "jlpt": 5,
            "user_lang": "en-US",
            "show_english": True,
            "english_on_top": False,
            "page_size": max(1, min(limit, 20)),
            "show_example_sentences": True,
            "sentence_furigana": True,
        }

    def _post(self, path: str, query: str, limit: int) -> dict[str, Any]:
        payload = {
            "query_str": query,
            "settings": self._settings(limit),
            "page": 1,
            "word_index": 0,
        }
        return fetch_json(
            self.base_url + path,
            method="POST",
            payload=payload,
            headers={
                "Origin": self.base_url,
                "Referer": self.base_url + "/",
            },
        )

    def _parse_word(self, raw: dict[str, Any]) -> ProviderWord:
        furigana = str(raw.get("furigana") or "")
        reading_raw = str(raw.get("reading") or "")
        furigana_text, furigana_reading = _parse_furigana(furigana)
        reading_text, reading_value = _parse_furigana(reading_raw)
        kanji_forms = [value for value in (reading_text, furigana_text) if value]
        kana_forms = [
            value for value in (reading_value, furigana_reading) if value
        ]
        for alt in raw.get("alt_readings") or []:
            if isinstance(alt, str) and alt:
                kana_forms.append(alt)

        senses: list[dict[str, Any]] = []
        meanings: list[str] = []
        pos: list[str] = []
        for sense in raw.get("senses") or []:
            if not isinstance(sense, dict):
                continue
            glosses = [
                str(item)
                for item in (sense.get("glosses") or [])
                if item is not None
            ]
            sense_pos = [
                _pos_label(item)
                for item in (sense.get("part_of_speech") or [])
                if item is not None
            ]
            senses.append(
                {
                    "glosses": glosses,
                    "pos": sense_pos,
                    "misc": sense.get("misc"),
                    "xref": sense.get("xref"),
                    "language": sense.get("language"),
                }
            )
            meanings.extend(glosses)
            pos.extend(sense_pos)

        pitch = [
            {
                "parts": accent.get("parts", []),
                "positions": accent.get("pos", []),
            }
            for accent in raw.get("accents") or []
            if isinstance(accent, dict)
        ]

        text = next((item for item in kanji_forms if item), None)
        if text is None:
            text = next((item for item in kana_forms if item), "")
        reading = kana_forms[0] if kana_forms else (furigana_reading or None)

        sequence = raw.get("sequence")
        return ProviderWord(
            id=str(sequence) if sequence is not None else text,
            text=text,
            reading=reading,
            common=bool(raw.get("is_common", False)),
            jlpt=_parse_level(raw.get("jlpt_lvl")),
            meanings=unique(meanings),
            pos=unique(pos),
            senses=senses,
            pitch=pitch,
        )

    def word_lookup(self, query: str, limit: int) -> dict[str, Any]:
        if not self.enabled:
            raise ProviderDisabled("Jotoba is disabled")
        response = self._post(WORD_PATH, query, limit)
        content = response.get("content") or {}
        raw_words = content.get("words") or []
        words = [
            self._parse_word(raw)
            for raw in raw_words[:limit]
            if isinstance(raw, dict)
        ]
        return self._word_payload(query, words, response)

    def _word_payload(
        self,
        query: str,
        words: list[ProviderWord],
        response: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "provider": self.name,
            "query": query,
            "attribution": self.attribution,
            "license": self.license,
            "cached": False,
            "words": [
                {
                    "id": word.id,
                    "text": word.text,
                    "reading": word.reading,
                    "common": word.common,
                    "jlpt": word.jlpt,
                    "meanings": word.meanings,
                    "pos": word.pos,
                    "senses": word.senses,
                    "pitch": word.pitch,
                    "tags": word.tags,
                }
                for word in words
            ],
            "pages": response.get("pages"),
            "current_page": response.get("current_page"),
        }

    def _parse_kanji(self, raw: dict[str, Any]) -> ProviderKanji:
        def readings(key: str) -> list[str]:
            values: list[str] = []
            for item in raw.get(key) or []:
                if isinstance(item, str):
                    values.append(item)
                elif isinstance(item, dict) and item.get("reading"):
                    values.append(str(item["reading"]))
            return unique(values)

        radical = raw.get("radical")
        if isinstance(radical, dict):
            radical = radical.get("character") or radical.get("literal")

        return ProviderKanji(
            literal=str(raw.get("literal") or ""),
            meanings=[str(item) for item in (raw.get("meanings") or [])],
            stroke_count=(
                int(raw["stroke_count"])
                if raw.get("stroke_count") is not None
                else None
            ),
            on_readings=readings("onyomi"),
            kun_readings=readings("kunyomi"),
            grade=raw.get("grade"),
            jlpt=_parse_level(raw.get("jlpt")),
            frequency=raw.get("frequency"),
            radical=str(radical) if radical else None,
            parts=[str(item) for item in (raw.get("parts") or [])],
            similar_kanji=[
                str(item) for item in (raw.get("similar_kanji") or [])
            ],
        )

    def kanji_lookup(self, literal: str) -> dict[str, Any]:
        if not self.enabled:
            raise ProviderDisabled("Jotoba is disabled")
        response = self._post(KANJI_PATH, literal, 4)
        content = response.get("content") or {}
        raw_kanji = [
            item for item in (content.get("kanji") or []) if isinstance(item, dict)
        ]
        kanji = [self._parse_kanji(item) for item in raw_kanji]
        return {
            "provider": self.name,
            "query": literal,
            "attribution": self.attribution,
            "license": self.license,
            "cached": False,
            "kanji": [
                {
                    "literal": item.literal,
                    "meanings": item.meanings,
                    "stroke_count": item.stroke_count,
                    "on_readings": item.on_readings,
                    "kun_readings": item.kun_readings,
                    "grade": item.grade,
                    "jlpt": item.jlpt,
                    "frequency": item.frequency,
                    "radical": item.radical,
                    "parts": item.parts,
                    "similar_kanji": item.similar_kanji,
                }
                for item in kanji
            ],
        }
