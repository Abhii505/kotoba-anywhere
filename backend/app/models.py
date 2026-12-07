"""SQLAlchemy models for the local-first Kotoba Everywhere database."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DictEntry(Base):
    __tablename__ = "dict_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="jmdict")
    source_id: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, index=True)
    is_common: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    common_rank: Mapped[int] = mapped_column(Integer, nullable=False, default=999)
    jlpt: Mapped[str | None] = mapped_column(String(8), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    forms: Mapped[list[EntryForm]] = relationship(
        back_populates="entry",
        cascade="all, delete-orphan",
        order_by="EntryForm.id",
    )
    senses: Mapped[list[Sense]] = relationship(
        back_populates="entry",
        cascade="all, delete-orphan",
        order_by="Sense.ord",
    )


class EntryForm(Base):
    __tablename__ = "entry_forms"
    __table_args__ = (
        UniqueConstraint("entry_id", "text", "kind", name="uq_entry_forms_entry_text_kind"),
        Index("ix_entry_forms_normalized", "normalized"),
        Index("ix_entry_forms_reading_norm", "reading_norm"),
        Index("ix_entry_forms_text", "text"),
        Index("ix_entry_forms_reading", "reading"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entry_id: Mapped[int] = mapped_column(
        ForeignKey("dict_entries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    text: Mapped[str] = mapped_column(String(128), nullable=False)
    reading: Mapped[str | None] = mapped_column(String(128), nullable=True)
    kind: Mapped[str] = mapped_column(String(8), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    normalized: Mapped[str] = mapped_column(String(128), nullable=False)
    reading_norm: Mapped[str | None] = mapped_column(String(128), nullable=True)

    entry: Mapped[DictEntry] = relationship(back_populates="forms")


class Sense(Base):
    __tablename__ = "senses"
    __table_args__ = (UniqueConstraint("entry_id", "ord", name="uq_senses_entry_ord"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entry_id: Mapped[int] = mapped_column(
        ForeignKey("dict_entries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ord: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    pos: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    misc: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    xref: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    entry: Mapped[DictEntry] = relationship(back_populates="senses")
    glosses: Mapped[list[Gloss]] = relationship(
        back_populates="sense",
        cascade="all, delete-orphan",
        order_by="Gloss.ord",
    )


class Gloss(Base):
    __tablename__ = "glosses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sense_id: Mapped[int] = mapped_column(
        ForeignKey("senses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ord: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    lang: Mapped[str] = mapped_column(String(8), nullable=False, default="eng")
    text: Mapped[str] = mapped_column(Text, nullable=False)

    sense: Mapped[Sense] = relationship(back_populates="glosses")


class Kanji(Base):
    __tablename__ = "kanji"

    literal: Mapped[str] = mapped_column(String(8), primary_key=True)
    stroke_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    grade: Mapped[int | None] = mapped_column(Integer, nullable=True)
    jlpt: Mapped[str | None] = mapped_column(String(8), nullable=True)
    frequency: Mapped[int | None] = mapped_column(Integer, nullable=True)
    radical: Mapped[str | None] = mapped_column(String(8), nullable=True)
    skip: Mapped[str | None] = mapped_column(String(16), nullable=True)
    meanings: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    on_readings: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    kun_readings: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    nanori: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)


class KanjiComponent(Base):
    __tablename__ = "kanji_components"
    __table_args__ = (
        UniqueConstraint("kanji", "component", "kind", name="uq_kanji_components"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kanji: Mapped[str] = mapped_column(
        ForeignKey("kanji.literal", ondelete="CASCADE"), nullable=False, index=True
    )
    component: Mapped[str] = mapped_column(String(8), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False, default="part")


class WordKanji(Base):
    __tablename__ = "word_kanji"

    entry_id: Mapped[int] = mapped_column(
        ForeignKey("dict_entries.id", ondelete="CASCADE"), primary_key=True
    )
    literal: Mapped[str] = mapped_column(
        ForeignKey("kanji.literal", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class Sentence(Base):
    __tablename__ = "sentences"
    __table_args__ = (
        UniqueConstraint("source", "source_id", name="uq_sentences_source_source_id"),
        Index("ix_sentences_lang", "lang"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    source_id: Mapped[str] = mapped_column(String(64), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    lang: Mapped[str] = mapped_column(String(8), nullable=False)
    license: Mapped[str | None] = mapped_column(String(64), nullable=True)


class SentenceLink(Base):
    __tablename__ = "sentence_links"

    sentence_id: Mapped[int] = mapped_column(
        ForeignKey("sentences.id", ondelete="CASCADE"), primary_key=True
    )
    translation_id: Mapped[int] = mapped_column(
        ForeignKey("sentences.id", ondelete="CASCADE"), primary_key=True
    )


class SentenceToken(Base):
    __tablename__ = "sentence_tokens"
    __table_args__ = (
        Index("ix_sentence_tokens_entry_id", "entry_id"),
        Index("ix_sentence_tokens_lemma", "lemma"),
        Index("uq_sentence_tokens_sentence_ord", "sentence_id", "ord", unique=True),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sentence_id: Mapped[int] = mapped_column(
        ForeignKey("sentences.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ord: Mapped[int] = mapped_column(Integer, nullable=False)
    surface: Mapped[str] = mapped_column(String(128), nullable=False)
    lemma: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reading: Mapped[str | None] = mapped_column(String(128), nullable=True)
    pos: Mapped[str | None] = mapped_column(String(64), nullable=True)
    entry_id: Mapped[int | None] = mapped_column(
        ForeignKey("dict_entries.id", ondelete="SET NULL"), nullable=True
    )


class Collection(Base):
    __tablename__ = "collections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    color: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    vocab_items: Mapped[list[VocabItem]] = relationship(
        secondary="vocab_collections",
        back_populates="collections",
        order_by="VocabItem.surface",
    )


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)

    vocab_items: Mapped[list[VocabItem]] = relationship(
        secondary="vocab_tags",
        back_populates="tags",
        order_by="VocabItem.surface",
    )


class VocabTag(Base):
    __tablename__ = "vocab_tags"

    vocab_item_id: Mapped[int] = mapped_column(
        ForeignKey("vocab_items.id", ondelete="CASCADE"), primary_key=True
    )
    tag_id: Mapped[int] = mapped_column(
        ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True
    )


class VocabCollection(Base):
    __tablename__ = "vocab_collections"

    vocab_item_id: Mapped[int] = mapped_column(
        ForeignKey("vocab_items.id", ondelete="CASCADE"), primary_key=True
    )
    collection_id: Mapped[int] = mapped_column(
        ForeignKey("collections.id", ondelete="CASCADE"), primary_key=True
    )


class VocabItem(Base):
    __tablename__ = "vocab_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    surface: Mapped[str] = mapped_column(String(128), nullable=False)
    normalized: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    entry_id: Mapped[int | None] = mapped_column(
        ForeignKey("dict_entries.id", ondelete="SET NULL"), nullable=True, index=True
    )
    legacy_key: Mapped[str | None] = mapped_column(String(128), nullable=True, unique=True)
    state: Mapped[str] = mapped_column(String(16), nullable=False, default="new")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    favorite: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    legacy_cache_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    cards: Mapped[list[Card]] = relationship(
        back_populates="vocab_item", cascade="all, delete-orphan"
    )
    collections: Mapped[list[Collection]] = relationship(
        secondary="vocab_collections",
        back_populates="vocab_items",
        order_by="Collection.name",
    )
    tags: Mapped[list[Tag]] = relationship(
        secondary="vocab_tags",
        back_populates="vocab_items",
        order_by="Tag.name",
    )


class Card(Base):
    __tablename__ = "cards"
    __table_args__ = (
        Index("uq_cards_vocab_format", "vocab_item_id", "format", unique=True),
        Index("ix_cards_due_at", "due_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vocab_item_id: Mapped[int] = mapped_column(
        ForeignKey("vocab_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    format: Mapped[str] = mapped_column(String(16), nullable=False, default="recall")
    ease: Mapped[float] = mapped_column(Float, nullable=False, default=2.5)
    interval_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reps: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    lapses: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    suspended: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    vocab_item: Mapped[VocabItem] = relationship(back_populates="cards")
    reviews: Mapped[list[Review]] = relationship(
        back_populates="card", cascade="all, delete-orphan"
    )


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    card_id: Mapped[int] = mapped_column(
        ForeignKey("cards.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    elapsed_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    prev_interval: Mapped[int | None] = mapped_column(Integer, nullable=True)
    next_interval: Mapped[int | None] = mapped_column(Integer, nullable=True)

    card: Mapped[Card] = relationship(back_populates="reviews")


class PracticeTest(Base):
    __tablename__ = "practice_tests"
    __table_args__ = (
        UniqueConstraint("source", "source_id", name="uq_practice_tests_source_source_id"),
        Index("ix_practice_tests_level_category", "level", "category"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="jtest4you")
    source_id: Mapped[str] = mapped_column(String(32), nullable=False)
    level: Mapped[str] = mapped_column(String(8), nullable=False, default="N5")
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    slug: Mapped[str] = mapped_column(String(256), nullable=False)
    url: Mapped[str] = mapped_column(String(512), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    question_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    blocks: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    new_words: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    attempts: Mapped[list[PracticeAttempt]] = relationship(
        back_populates="test", cascade="all, delete-orphan"
    )


class PracticeAttempt(Base):
    __tablename__ = "practice_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    test_id: Mapped[int] = mapped_column(
        ForeignKey("practice_tests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    total: Mapped[int] = mapped_column(Integer, nullable=False)
    answers: Mapped[dict[str, int]] = mapped_column(JSON, nullable=False, default=dict)
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    test: Mapped[PracticeTest] = relationship(back_populates="attempts")


class ProviderCache(Base):
    __tablename__ = "provider_cache"
    __table_args__ = (
        UniqueConstraint("provider", "key", name="uq_provider_cache_provider_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    key: Mapped[str] = mapped_column(String(256), nullable=False)
    payload: Mapped[Any] = mapped_column(JSON, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RoadmapProgress(Base):
    __tablename__ = "roadmap_progress"
    __table_args__ = (
        UniqueConstraint(
            "level", "skill", "item_key", name="uq_roadmap_progress_level_skill_item"
        ),
        Index("ix_roadmap_progress_level", "level"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    level: Mapped[str] = mapped_column(String(8), nullable=False)
    skill: Mapped[str] = mapped_column(String(32), nullable=False)
    item_key: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="completed")
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )


class Setting(Base):
    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)
