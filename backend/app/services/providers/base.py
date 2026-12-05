"""Shared types and helpers for optional enrichment providers."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any


class ProviderError(RuntimeError):
    """Base error for a provider lookup."""


class ProviderDisabled(ProviderError):
    """Raised when a provider is disabled by configuration."""


def env_enabled(name: str, default: bool = True) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() not in {"0", "false", "no", "off", "disabled"}


def env_int(name: str, default: int, minimum: int, maximum: int) -> int:
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return min(max(value, minimum), maximum)


@dataclass(frozen=True)
class ProviderInfo:
    name: str
    label: str
    enabled: bool
    capabilities: tuple[str, ...]
    attribution: str
    license: str
    base_url: str
    cache_ttl_seconds: int
    notes: str = ""
    cache_entries: int = 0
    last_fetched_at: str | None = None


@dataclass
class ProviderWord:
    id: str
    text: str
    reading: str | None = None
    common: bool = False
    jlpt: str | None = None
    meanings: list[str] = field(default_factory=list)
    pos: list[str] = field(default_factory=list)
    senses: list[dict[str, Any]] = field(default_factory=list)
    pitch: list[dict[str, Any]] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)


@dataclass
class ProviderKanji:
    literal: str
    meanings: list[str] = field(default_factory=list)
    stroke_count: int | None = None
    on_readings: list[str] = field(default_factory=list)
    kun_readings: list[str] = field(default_factory=list)
    grade: int | None = None
    jlpt: str | None = None
    frequency: int | None = None
    radical: str | None = None
    parts: list[str] = field(default_factory=list)
    similar_kanji: list[str] = field(default_factory=list)


def unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        if value and value not in seen:
            seen.add(value)
            out.append(value)
    return out
