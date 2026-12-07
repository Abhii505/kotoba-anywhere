"""Pydantic request/response models for the HTTP API."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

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


class CollectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    color: str | None = None
    created_at: datetime


class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    color: str | None = Field(default=None, max_length=16)


class CollectionUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    color: str | None = Field(default=None, max_length=16)


class TagOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class TagCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)


class TagUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=64)


class VocabItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    surface: str
    normalized: str
    entry_id: int | None = None
    state: str
    notes: str
    favorite: bool
    collections: list[CollectionOut] = Field(default_factory=list)
    tags: list[TagOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class VocabCreateRequest(BaseModel):
    surface: str = Field(min_length=1, max_length=128)
    state: str = "new"
    notes: str = ""
    favorite: bool = False
    entry_id: int | None = None
    collection_ids: list[int] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class VocabUpdateRequest(BaseModel):
    state: str | None = None
    notes: str | None = None
    favorite: bool | None = None
    collection_ids: list[int] | None = None
    tags: list[str] | None = None


class VocabExportItem(BaseModel):
    surface: str
    normalized: str
    entry_id: int | None = None
    state: str
    notes: str
    favorite: bool
    collections: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class VocabImportItem(BaseModel):
    surface: str = Field(min_length=1, max_length=128)
    state: str = "new"
    notes: str = ""
    favorite: bool = False
    entry_id: int | None = None
    collections: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class VocabImportRequest(BaseModel):
    version: int = 3
    items: list[VocabImportItem] = Field(default_factory=list)
    collections: list[CollectionCreate] = Field(default_factory=list)


class VocabExport(BaseModel):
    version: int = 3
    exportedAt: datetime
    collections: list[CollectionOut] = Field(default_factory=list)
    items: list[VocabExportItem] = Field(default_factory=list)


class VocabImportResponse(BaseModel):
    imported: int
    created: int
    updated: int
    skipped: int = 0
    collections: int
    tags: int


class CardCreateRequest(BaseModel):
    vocab_item_id: int
    format: Literal["recall", "recognition", "production"] = "recall"


class CardUpdateRequest(BaseModel):
    suspended: bool


class CardOut(BaseModel):
    id: int
    vocab_item_id: int
    format: str
    ease: float
    interval_days: int
    reps: int
    lapses: int
    due_at: datetime | None = None
    suspended: bool
    surface: str
    reading: str | None = None
    meanings: list[str] = Field(default_factory=list)
    vocab_state: str
    notes: str
    favorite: bool


class ReviewRequest(BaseModel):
    rating: int = Field(ge=1, le=4)
    elapsed_ms: int | None = Field(default=None, ge=0)


class ReviewOut(BaseModel):
    id: int
    card_id: int
    rating: int
    reviewed_at: datetime
    elapsed_ms: int | None = None
    prev_interval: int | None = None
    next_interval: int | None = None
    card: CardOut


class SrsStats(BaseModel):
    total_cards: int
    due_count: int
    reviewed_today: int
    daily_target: int
    accuracy_today: int
    suspended: int


class SrsSettings(BaseModel):
    daily_target: int


class SrsSettingsUpdate(BaseModel):
    daily_target: int = Field(ge=1, le=500)


class SrsBulkResponse(BaseModel):
    created: int
    existing: int
    total: int


class PracticeOptionOut(BaseModel):
    value: int
    text: str


class PracticeBlockOut(BaseModel):
    type: Literal["text", "audio", "image", "question"]
    text: str | None = None
    src: str | None = None
    alt: str | None = None
    number: int | None = None
    prompt: str | None = None
    options: list[PracticeOptionOut] = Field(default_factory=list)


class PracticeTestSummary(BaseModel):
    id: int
    category: str
    title: str
    slug: str
    url: str
    sequence: int
    question_count: int
    attempt_count: int = 0
    best_score: int | None = None


class PracticeTestOut(BaseModel):
    id: int
    source: str
    category: str
    level: str
    title: str
    slug: str
    url: str
    question_count: int
    blocks: list[PracticeBlockOut] = Field(default_factory=list)
    new_words: list[str] = Field(default_factory=list)
    attempt_count: int = 0
    best_score: int | None = None


class PracticeSubmitRequest(BaseModel):
    answers: dict[str, int] = Field(default_factory=dict)


class PracticeQuestionResult(BaseModel):
    number: int
    selected: int | None = None
    correct: int
    is_correct: bool
    explanation: str | None = None


class PracticeSubmitOut(BaseModel):
    test_id: int
    score: int
    total: int
    best_score: int
    results: list[PracticeQuestionResult] = Field(default_factory=list)


class StatsActivityDay(BaseModel):
    date: str
    reviews: int
    practice_attempts: int
    practice_questions: int
    practice_correct: int


class StatsSummary(BaseModel):
    total_vocab: int
    new_vocab: int
    seen_vocab: int
    known_vocab: int
    total_cards: int
    due_cards: int
    total_reviews: int
    reviews_today: int
    accuracy_today: int
    review_accuracy: int
    study_streak: int
    longest_streak: int
    study_days: int
    practice_attempts: int
    practice_questions: int
    practice_correct: int
    practice_accuracy: int
    jlpt_labeled: int
    unlabeled_vocab: int
    activity: list[StatsActivityDay] = Field(default_factory=list)


class JlptLevelStats(BaseModel):
    level: str
    dict_total: int
    vocab_total: int
    vocab_new: int
    vocab_seen: int
    vocab_known: int
    cards_total: int
    cards_due: int
    reviews_total: int
    reviews_correct: int
    review_accuracy: int
    practice_tests: int
    practice_attempts: int
    practice_questions: int
    practice_correct: int
    practice_accuracy: int


class PracticeCategoryStats(BaseModel):
    category: str
    tests: int
    attempts: int
    questions: int
    correct: int
    accuracy: int


class JlptStats(BaseModel):
    levels: list[JlptLevelStats] = Field(default_factory=list)
    categories: list[PracticeCategoryStats] = Field(default_factory=list)


class SentenceEntryOut(BaseModel):
    id: int
    forms: list[str] = Field(default_factory=list)
    readings: list[str] = Field(default_factory=list)
    meanings: list[str] = Field(default_factory=list)
    jlpt: str | None = None
    is_common: bool = False


class SentenceTokenOut(BaseModel):
    ord: int
    surface: str
    lemma: str | None = None
    reading: str | None = None
    pos: str | None = None
    entry_id: int | None = None
    entry: SentenceEntryOut | None = None


class SentenceTranslationOut(BaseModel):
    id: int
    text: str
    lang: str
    license: str | None = None


class SentenceSummaryOut(BaseModel):
    id: int
    text: str
    lang: str
    license: str | None = None
    translation: str | None = None
    token_count: int = 0
    linked_count: int = 0


class SentenceDetailOut(SentenceSummaryOut):
    tokens: list[SentenceTokenOut] = Field(default_factory=list)
    translations: list[SentenceTranslationOut] = Field(default_factory=list)


class SentenceListOut(BaseModel):
    query: str | None = None
    total: int
    results: list[SentenceSummaryOut] = Field(default_factory=list)


class SentenceExtractRequest(BaseModel):
    include_particles: bool = False
    state: Literal["new", "seen", "known"] = "new"


class SentenceExtractOut(BaseModel):
    added: int
    existing: int
    total: int
    words: list[str] = Field(default_factory=list)

class ProviderStatusOut(BaseModel):
    name: str
    label: str
    enabled: bool
    capabilities: list[str] = Field(default_factory=list)
    attribution: str
    license: str
    base_url: str
    cache_ttl_seconds: int
    notes: str = ""
    cache_entries: int = 0
    last_fetched_at: str | None = None


class ProviderSenseOut(BaseModel):
    glosses: list[str] = Field(default_factory=list)
    pos: list[str] = Field(default_factory=list)
    misc: str | None = None
    xref: str | None = None
    language: str | None = None


class ProviderWordOut(BaseModel):
    id: str
    text: str
    reading: str | None = None
    common: bool = False
    jlpt: str | None = None
    meanings: list[str] = Field(default_factory=list)
    pos: list[str] = Field(default_factory=list)
    senses: list[ProviderSenseOut] = Field(default_factory=list)
    pitch: list[dict[str, Any]] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class ProviderKanjiOut(BaseModel):
    literal: str
    meanings: list[str] = Field(default_factory=list)
    stroke_count: int | None = None
    on_readings: list[str] = Field(default_factory=list)
    kun_readings: list[str] = Field(default_factory=list)
    grade: int | None = None
    jlpt: str | None = None
    frequency: int | None = None
    radical: str | None = None
    parts: list[str] = Field(default_factory=list)
    similar_kanji: list[str] = Field(default_factory=list)


class ProviderWordResponse(BaseModel):
    provider: str
    query: str
    attribution: str
    license: str
    cached: bool = False
    words: list[ProviderWordOut] = Field(default_factory=list)
    pages: int | None = None
    current_page: int | None = None


class ProviderKanjiResponse(BaseModel):
    provider: str
    query: str
    attribution: str
    license: str
    cached: bool = False
    kanji: list[ProviderKanjiOut] = Field(default_factory=list)


class ProviderCacheClearOut(BaseModel):
    cleared: int

class RoadmapPlanOut(BaseModel):
    active_level: Literal["N5", "N4", "N3", "N2"]
    daily_minutes: int
    target_date: date | None = None
    onboarded: bool


class RoadmapPlanUpdate(BaseModel):
    active_level: Literal["N5", "N4", "N3", "N2"] | None = None
    daily_minutes: int | None = Field(default=None, ge=5, le=240)
    target_date: date | None = None


class RoadmapSkillOut(BaseModel):
    skill: str
    label: str
    availability: Literal["available", "practice_only", "unclear", "missing"]
    available_count: int
    unit: str
    detail: str
    progress_percent: int | None = None
    progress_label: str | None = None
    action: Literal["practice", "vocabulary", "sentences", "flashcards", "none"] = "none"


class RoadmapLevelOut(BaseModel):
    level: Literal["N5", "N4", "N3", "N2"]
    label: str
    active: bool
    content_status: Literal["available", "partial", "gap"]
    progress_percent: int
    ready_to_advance: bool
    summary: str
    gaps: list[str] = Field(default_factory=list)
    skills: list[RoadmapSkillOut] = Field(default_factory=list)


class RoadmapTodayTask(BaseModel):
    key: str
    kind: Literal["review", "vocabulary", "practice", "sentence"]
    title: str
    description: str
    count: int
    target: int | None = None
    unit: str
    status: Literal["available", "done", "gap"]
    action: Literal["practice", "vocabulary", "sentences", "flashcards", "none"] = "none"
    practice_test_id: int | None = None
    sentence_id: int | None = None
    sentence_translation: str | None = None
    details: dict[str, int] = Field(default_factory=dict)


class RoadmapTodayOut(BaseModel):
    date: date
    plan: RoadmapPlanOut
    streak: int
    tasks: list[RoadmapTodayTask] = Field(default_factory=list)
    next_level: Literal["N5", "N4", "N3", "N2"] | None = None


class RoadmapProgressUpdate(BaseModel):
    level: Literal["N5", "N4", "N3", "N2"]
    skill: Literal[
        "vocabulary",
        "kanji",
        "grammar",
        "reading",
        "listening",
        "sentences",
        "review",
    ]
    item_key: str = Field(min_length=1, max_length=128)
    status: Literal["completed", "reset"] = "completed"
    note: str = Field(default="", max_length=1000)


class RoadmapProgressOut(BaseModel):
    level: str
    skill: str
    item_key: str
    status: str
    note: str = ""
    completed_at: datetime | None = None
