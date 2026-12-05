"""TTL cache helpers backed by the provider_cache table."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ...models import ProviderCache


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def cache_key(operation: str, query: str, limit: int | None = None) -> str:
    normalized = " ".join(query.strip().split()).casefold()
    suffix = f":{limit}" if limit is not None else ""
    return f"{operation}:{normalized}{suffix}"[:256]


def get_cached(session: Session, provider: str, key: str) -> dict[str, Any] | None:
    stmt = select(ProviderCache).where(
        ProviderCache.provider == provider,
        ProviderCache.key == key,
    )
    row = session.execute(stmt).scalar_one_or_none()
    if row is None:
        return None
    expires = row.expires_at
    if expires is not None:
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires <= utcnow():
            session.delete(row)
            session.commit()
            return None
    return row.payload


def set_cached(
    session: Session,
    provider: str,
    key: str,
    payload: dict[str, Any],
    ttl_seconds: int,
) -> None:
    now = utcnow()
    expires_at = now + timedelta(seconds=max(ttl_seconds, 1))
    stmt = select(ProviderCache).where(
        ProviderCache.provider == provider,
        ProviderCache.key == key,
    )
    row = session.execute(stmt).scalar_one_or_none()
    if row is None:
        row = ProviderCache(
            provider=provider,
            key=key,
            payload=payload,
            fetched_at=now,
            expires_at=expires_at,
        )
        session.add(row)
    else:
        row.payload = payload
        row.fetched_at = now
        row.expires_at = expires_at
    session.commit()


def clear_cached(session: Session, provider: str | None = None) -> int:
    stmt = delete(ProviderCache)
    if provider is not None:
        stmt = stmt.where(ProviderCache.provider == provider)
    result = session.execute(stmt)
    session.commit()
    return int(result.rowcount or 0)
