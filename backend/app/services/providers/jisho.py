"""Jisho enrichment adapter.

Jisho's public word-search endpoint is optional enrichment only. The adapter
does not use hard-coded session cookies; if Jisho rejects an anonymous request,
the failure is reported to the caller and local search remains unaffected.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

from .base import (
    ProviderDisabled,
    ProviderInfo,
    ProviderWord,
    env_enabled,
    env_int,
    unique,
)
from .http import ProviderHTTPError, fetch_json

BASE_URL = "https://jisho.org"
SEARCH_PATH = "/api/v1/search/words"
ATTRIBUTION = "Jisho.org; dictionary data from EDRDG/JMdict and other upstream sources."
LICENSE = "Jisho data inherits upstream licences; do not redistribute audio."


def _parse_levels(tags: list[str]) -> str | None:
    for tag in tags:
        text = str(tag).lower()
        if text.startswith("jlpt-n") and text[6:].isdigit():
            return f"N{text[6:]}"
    return None


class JishoProvider:
    name = "jisho"
    label = "Jisho"
    capabilities = ("word",)
    base_url = BASE_URL
    attribution = ATTRIBUTION
    license = LICENSE

    @property
    def enabled(self) -> bool:
        return env_enabled("KOTOBA_PROVIDER_JISHO_ENABLED", True)

    @property
    def cache_ttl_seconds(self) -> int:
        return env_int("KOTOBA_PROVIDER_JISHO_TTL", 86400, 60, 604800)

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
            notes="Word enrichment only; may rate-limit anonymous requests.",
        )

    def _parse_word(self, raw: dict[str, Any]) -> ProviderWord:
        japanese = [
            item for item in (raw.get("japanese") or []) if isinstance(item, dict)
        ]
        words = [
            str(item["word"]) for item in japanese if item.get("word") is not None
        ]
        readings = [
            str(item["reading"])
            for item in japanese
            if item.get("reading") is not None
        ]
        text = words[0] if words else (readings[0] if readings else "")
        reading = readings[0] if readings else None

        meanings: list[str] = []
        pos: list[str] = []
        senses: list[dict[str, Any]] = []
        for sense in raw.get("senses") or []:
            if not isinstance(sense, dict):
                continue
            definitions = [
                str(item)
                for item in (sense.get("english_definitions") or [])
                if item is not None
            ]
            sense_pos = [
                str(item)
                for item in (sense.get("parts_of_speech") or [])
                if item is not None
            ]
            meanings.extend(definitions)
            pos.extend(sense_pos)
            senses.append(
                {
                    "glosses": definitions,
                    "pos": sense_pos,
                    "misc": ", ".join(
                        str(item) for item in (sense.get("tags") or [])
                    )
                    or None,
                    "xref": ", ".join(
                        str(item) for item in (sense.get("see_also") or [])
                    )
                    or None,
                    "language": "English",
                }
            )

        slug = str(raw.get("slug") or text)
        return ProviderWord(
            id=slug,
            text=text,
            reading=reading,
            common=bool(raw.get("is_common", False)),
            jlpt=_parse_levels(list(raw.get("jlpt") or [])),
            meanings=unique(meanings),
            pos=unique(pos),
            senses=senses,
            tags=[str(item) for item in (raw.get("tags") or [])],
        )

    def word_lookup(self, query: str, limit: int) -> dict[str, Any]:
        if not self.enabled:
            raise ProviderDisabled("Jisho is disabled")
        params = urlencode({"keyword": query, "page": 1})
        response = fetch_json(
            f"{self.base_url}{SEARCH_PATH}?{params}",
            headers={"Referer": self.base_url + "/"},
        )
        meta = response.get("meta") or {}
        if meta.get("status") not in (None, 200):
            raise ProviderHTTPError(f"Jisho API error: {meta}")
        raw_words = response.get("data") or []
        words = [
            self._parse_word(raw)
            for raw in raw_words[:limit]
            if isinstance(raw, dict)
        ]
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
            "pages": None,
            "current_page": 1,
        }
