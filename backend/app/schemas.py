"""Pydantic request/response models for the HTTP API."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class FormOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    text: str
    reading: str | None = None
    kind: str
    is_primary: bool


class SenseOut(BaseModel):
    pos: list[str] = Field(default_factory=list)
    misc: list[str] = Field(default_factory=list)
    xref: list[str] = Field(default_factory=list)
    glosses: list[str] = Field(default_factory=list)


class EntryOut(BaseModel):
    id: int
    source: str
    source_id: str
    is_common: bool
    jlpt: str | None = None
    forms: list[FormOut] = Field(default_factory=list)
    readings: list[str] = Field(default_factory=list)
    meanings: list[str] = Field(default_factory=list)
    pos: list[str] = Field(default_factory=list)
    senses: list[SenseOut] = Field(default_factory=list)


class SearchResponse(BaseModel):
    query: str
    normalized: str
    total: int
    results: list[EntryOut] = Field(default_factory=list)


class KanjiComponentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    component: str
    kind: str


class KanjiOut(BaseModel):
    literal: str
    stroke_count: int | None = None
    grade: int | None = None
    jlpt: str | None = None
    frequency: int | None = None
    radical: str | None = None
    skip: str | None = None
    meanings: list[str] = Field(default_factory=list)
    on_readings: list[str] = Field(default_factory=list)
    kun_readings: list[str] = Field(default_factory=list)
    nanori: list[str] = Field(default_factory=list)
    components: list[KanjiComponentOut] = Field(default_factory=list)
    has_svg: bool = False


class LegacyImportRequest(BaseModel):
    vocabStatuses: dict[str, str] = Field(default_factory=dict)
    dictCache: dict[str, dict[str, Any]] = Field(default_factory=dict)


class LegacyImportResponse(BaseModel):
    imported: int
    linked: int
    unlinked: int
    skipped: int


class VocabItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    surface: str
    normalized: str
    entry_id: int | None = None
    state: str
    notes: str
    favorite: bool
    created_at: datetime
    updated_at: datetime


class VocabUpdateRequest(BaseModel):
    state: str | None = None
    notes: str | None = None
    favorite: bool | None = None


class VocabExport(BaseModel):
    version: int = 2
    exportedAt: datetime
    items: list[VocabItemOut] = Field(default_factory=list)
