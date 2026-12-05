"""Provider registry, status reporting, and cached lookups."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...models import ProviderCache
from .base import ProviderDisabled, ProviderError, ProviderInfo
from .cache import cache_key, clear_cached, get_cached, set_cached
from .jisho import JishoProvider
from .jotoba import JotobaProvider

PROVIDERS = {
    "jotoba": JotobaProvider(),
    "jisho": JishoProvider(),
}


def get_provider(name: str):
    provider = PROVIDERS.get(name.strip().lower())
    if provider is None:
        raise ProviderError(f"Unknown provider: {name}")
    return provider


def provider_status(session: Session) -> list[ProviderInfo]:
    rows = session.execute(
        select(
            ProviderCache.provider,
            func.count(ProviderCache.id),
            func.max(ProviderCache.fetched_at),
        ).group_by(ProviderCache.provider)
    ).all()
    stats = {
        str(provider): (int(count), fetched_at)
        for provider, count, fetched_at in rows
    }
    statuses: list[ProviderInfo] = []
    for name, provider in PROVIDERS.items():
        count, fetched_at = stats.get(name, (0, None))
        statuses.append(
            replace(
                provider.info(),
                cache_entries=count,
                last_fetched_at=(
                    fetched_at.isoformat() if fetched_at is not None else None
                ),
            )
        )
    return statuses


def lookup_word(
    session: Session,
    query: str,
    provider_name: str,
    limit: int,
    *,
    use_cache: bool = True,
) -> dict[str, Any]:
    provider = get_provider(provider_name)
    if "word" not in provider.capabilities:
        raise ProviderError(f"{provider.label} does not support word lookups")
    if not provider.enabled:
        raise ProviderDisabled(f"{provider.label} is disabled")

    key = cache_key("word", query, limit)
    if use_cache:
        cached = get_cached(session, provider.name, key)
        if cached is not None:
            payload = dict(cached)
            payload["cached"] = True
            return payload

    payload = provider.word_lookup(query, limit)
    payload["cached"] = False
    if use_cache:
        set_cached(
            session,
            provider.name,
            key,
            payload,
            provider.cache_ttl_seconds,
        )
    return payload


def lookup_kanji(
    session: Session,
    literal: str,
    provider_name: str,
    *,
    use_cache: bool = True,
) -> dict[str, Any]:
    provider = get_provider(provider_name)
    if "kanji" not in provider.capabilities:
        raise ProviderError(f"{provider.label} does not support kanji lookups")
    if not provider.enabled:
        raise ProviderDisabled(f"{provider.label} is disabled")

    key = cache_key("kanji", literal)
    if use_cache:
        cached = get_cached(session, provider.name, key)
        if cached is not None:
            payload = dict(cached)
            payload["cached"] = True
            return payload

    payload = provider.kanji_lookup(literal)
    payload["cached"] = False
    if use_cache:
        set_cached(
            session,
            provider.name,
            key,
            payload,
            provider.cache_ttl_seconds,
        )
    return payload


def clear_provider_cache(session: Session, provider: str | None = None) -> int:
    if provider is not None:
        get_provider(provider)
        provider = provider.strip().lower()
    return clear_cached(session, provider)
