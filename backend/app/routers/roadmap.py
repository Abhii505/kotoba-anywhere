"""Guided roadmap endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import (
    RoadmapLevelOut,
    RoadmapPlanOut,
    RoadmapPlanUpdate,
    RoadmapProgressOut,
    RoadmapProgressUpdate,
    RoadmapTodayOut,
)
from ..services import roadmap as service

router = APIRouter(prefix="/roadmap", tags=["roadmap"])


def _check_level(level: str) -> str:
    if level not in service.ROADMAP_LEVELS:
        raise HTTPException(status_code=404, detail="Roadmap level not found")
    return level


@router.get("", response_model=list[RoadmapLevelOut])
def get_roadmap(db: Session = Depends(get_db)) -> list[RoadmapLevelOut]:
    return service.get_roadmap(db)


@router.get("/today", response_model=RoadmapTodayOut)
def get_today(db: Session = Depends(get_db)) -> RoadmapTodayOut:
    return service.get_today(db)


@router.put("/plan", response_model=RoadmapPlanOut)
def update_plan(
    payload: RoadmapPlanUpdate, db: Session = Depends(get_db)
) -> RoadmapPlanOut:
    return service.update_plan(
        db,
        active_level=payload.active_level,
        daily_minutes=payload.daily_minutes,
        target_date=payload.target_date,
        fields=set(payload.model_fields_set),
    )


@router.patch("/progress", response_model=RoadmapProgressOut)
def update_progress(
    payload: RoadmapProgressUpdate, db: Session = Depends(get_db)
) -> RoadmapProgressOut:
    return service.upsert_progress(
        db,
        level=payload.level,
        skill=payload.skill,
        item_key=payload.item_key.strip(),
        status=payload.status,
        note=payload.note.strip(),
    )


@router.get("/levels/{level}", response_model=RoadmapLevelOut)
def get_level(level: str, db: Session = Depends(get_db)) -> RoadmapLevelOut:
    return service.get_level(db, _check_level(level))
