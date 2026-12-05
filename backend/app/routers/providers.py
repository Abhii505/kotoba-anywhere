"""Optional external enrichment endpoints."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import (
    ProviderCacheClearOut,
    ProviderKanjiResponse,
    ProviderStatusOut,
    ProviderWordResponse,
)
from ..services.providers import (
    ProviderDisabled,
    ProviderError,
    ProviderHTTPError,
    clear_provider_cache,
    lookup_kanji,
    lookup_word,
    provider_status,
)

router = APIRouter(prefix="/providers", tags=["providers"])


@router.get("", response_model=list[ProviderStatusOut])
def list_providers(db: Session = Depends(get_db)) -> list[ProviderStatusOut]:
    return [ProviderStatusOut(**asdict(item)) for item in provider_status(db)]


@router.get("/word", response_model=ProviderWordResponse)
def enrich_word(
    q: str = Query(..., min_length=1, max_length=128),
    provider: str = Query("jotoba", min_length=1, max_length=32),
    limit: int = Query(5, ge=1, le=20),
    cache: bool = Query(True),
    db: Session = Depends(get_db),
) -> ProviderWordResponse:
    try:
        payload = lookup_word(db, q, provider, limit, use_cache=cache)
    except ProviderDisabled as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ProviderHTTPError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ProviderWordResponse(**payload)


@router.get("/kanji/{literal}", response_model=ProviderKanjiResponse)
def enrich_kanji(
    literal: str = Path(..., min_length=1, max_length=8),
    provider: str = Query("jotoba", min_length=1, max_length=32),
    cache: bool = Query(True),
    db: Session = Depends(get_db),
) -> ProviderKanjiResponse:
    try:
        payload = lookup_kanji(db, literal, provider, use_cache=cache)
    except ProviderDisabled as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ProviderHTTPError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ProviderKanjiResponse(**payload)


@router.delete("/cache", response_model=ProviderCacheClearOut)
def clear_cache(
    provider: str | None = Query(None, min_length=1, max_length=32),
    db: Session = Depends(get_db),
) -> ProviderCacheClearOut:
    try:
        cleared = clear_provider_cache(db, provider)
    except ProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ProviderCacheClearOut(cleared=cleared)
