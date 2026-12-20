"""SQLAlchemy ORM models designed for SQLite initially and PostgreSQL portability."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class Lesson(Base):
    __tablename__ = "lessons"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    topic: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="")
    source_notes_text: Mapped[str] = mapped_column(Text, default="")
    difficulty_range: Mapped[str] = mapped_column(String(80), default="Beginner to Advanced")
    video_language: Mapped[str] = mapped_column(String(16), default="en")
    total_duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    mode: Mapped[str] = mapped_column(String(32), default="live")  # live | demo | partial
    coverage_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    coverage_report: Mapped[dict] = mapped_column(JSON, default=dict)
    warnings: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    subtopics: Mapped[list["Subtopic"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan", order_by="Subtopic.order_index"
    )
    candidates: Mapped[list["VideoCandidate"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan"
    )
    segments: Mapped[list["LessonSegment"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan", order_by="LessonSegment.order_index"
    )
    chat_messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan", order_by="ChatMessage.created_at"
    )
    notes: Mapped["LessonNote | None"] = relationship(
        back_populates="lesson", cascade="all, delete-orphan", uselist=False
    )
    quiz_set: Mapped["QuizSet | None"] = relationship(
        back_populates="lesson", cascade="all, delete-orphan", uselist=False
    )
    bookmarks: Mapped[list["Bookmark"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan", order_by="Bookmark.created_at"
    )
    flashcards: Mapped[list["Flashcard"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan", order_by="Flashcard.created_at"
    )


class Subtopic(Base):
    __tablename__ = "subtopics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    difficulty: Mapped[str] = mapped_column(String(40), default="beginner")  # beginner|intermediate|advanced
    search_query: Mapped[str] = mapped_column(String(300), default="")
    key_concepts: Mapped[list] = mapped_column(JSON, default=list)
    is_covered: Mapped[bool] = mapped_column(Boolean, default=False)

    lesson: Mapped["Lesson"] = relationship(back_populates="subtopics")


class VideoCandidate(Base):
    __tablename__ = "video_candidates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    subtopic_title: Mapped[str] = mapped_column(String(300), nullable=False)
    video_id: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(400), nullable=False)
    channel_name: Mapped[str] = mapped_column(String(200), default="")
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    thumbnail_url: Mapped[str] = mapped_column(String(500), default="")
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    description: Mapped[str] = mapped_column(Text, default="")
    language: Mapped[str] = mapped_column(String(32), default="en")
    source_type: Mapped[str] = mapped_column(String(64), default="youtube")
    embeddable: Mapped[bool] = mapped_column(Boolean, default=True)
    has_transcript: Mapped[bool] = mapped_column(Boolean, default=False)
    transcript_excerpt: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="needs_review")  # selected|needs_review|rejected
    rejection_reason: Mapped[str] = mapped_column(Text, default="")
    score_total: Mapped[float] = mapped_column(Float, default=0.0)
    score_breakdown: Mapped[dict] = mapped_column(JSON, default=dict)
    evaluation_notes: Mapped[str] = mapped_column(Text, default="")
    accuracy_disclaimer: Mapped[str] = mapped_column(
        String(300),
        default="AI relevance score reflects alignment with metadata/transcript only, not verified factual accuracy.",
    )

    lesson: Mapped["Lesson"] = relationship(back_populates="candidates")


class LessonSegment(Base):
    __tablename__ = "lesson_segments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    subtopic_title: Mapped[str] = mapped_column(String(300), nullable=False)
    chapter_title: Mapped[str] = mapped_column(String(300), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(40), default="beginner")
    video_id: Mapped[str] = mapped_column(String(64), nullable=False)
    video_title: Mapped[str] = mapped_column(String(400), nullable=False)
    channel_name: Mapped[str] = mapped_column(String(200), default="")
    video_url: Mapped[str] = mapped_column(String(500), nullable=False)
    thumbnail_url: Mapped[str] = mapped_column(String(500), default="")
    source_type: Mapped[str] = mapped_column(String(64), default="youtube")
    embeddable: Mapped[bool] = mapped_column(Boolean, default=True)
    start_seconds: Mapped[int] = mapped_column(Integer, default=0)
    end_seconds: Mapped[int] = mapped_column(Integer, default=0)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    summary: Mapped[str] = mapped_column(Text, default="")
    key_points: Mapped[list] = mapped_column(JSON, default=list)
    transcript_snippet: Mapped[str] = mapped_column(Text, default="")
    relevance_score: Mapped[float] = mapped_column(Float, default=0.0)
    score_breakdown: Mapped[dict] = mapped_column(JSON, default=dict)
    selection_status: Mapped[str] = mapped_column(String(32), default="selected")  # selected|needs_review
    transition_note: Mapped[str] = mapped_column(Text, default="")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)

    lesson: Mapped["Lesson"] = relationship(back_populates="segments")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user | assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    chapter_context: Mapped[str] = mapped_column(String(300), default="")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    lesson: Mapped["Lesson"] = relationship(back_populates="chat_messages")


class LessonNote(Base):
    __tablename__ = "lesson_notes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    lesson_id: Mapped[str] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"), unique=True, index=True
    )
    content: Mapped[dict] = mapped_column(JSON, default=dict)
    markdown: Mapped[str] = mapped_column(Text, default="")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    lesson: Mapped["Lesson"] = relationship(back_populates="notes")


class QuizSet(Base):
    __tablename__ = "quiz_sets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    lesson_id: Mapped[str] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"), unique=True, index=True
    )
    mcqs: Mapped[list] = mapped_column(JSON, default=list)
    short_answers: Mapped[list] = mapped_column(JSON, default=list)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    lesson: Mapped["Lesson"] = relationship(back_populates="quiz_set")


class PipelineJob(Base):
    __tablename__ = "pipeline_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    topic: Mapped[str] = mapped_column(String(300), nullable=False)
    mode: Mapped[str] = mapped_column(String(32), default="auto")  # auto | live | demo
    language: Mapped[str] = mapped_column(String(16), default="en")
    status: Mapped[str] = mapped_column(String(32), default="queued")  # queued|running|completed|failed
    stage: Mapped[str] = mapped_column(String(64), default="queued")
    stage_label: Mapped[str] = mapped_column(String(200), default="Queued")
    progress_pct: Mapped[int] = mapped_column(Integer, default=0)
    lesson_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    logs: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )


class Bookmark(Base):
    __tablename__ = "bookmarks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    segment_id: Mapped[str] = mapped_column(String(36), default="")
    chapter_index: Mapped[int] = mapped_column(Integer, default=0)
    chapter_title: Mapped[str] = mapped_column(String(300), default="")
    timestamp_seconds: Mapped[int] = mapped_column(Integer, default=0)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    lesson: Mapped["Lesson"] = relationship(back_populates="bookmarks")


class Flashcard(Base):
    __tablename__ = "flashcards"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    front: Mapped[str] = mapped_column(Text, nullable=False)
    back: Mapped[str] = mapped_column(Text, nullable=False)
    chapter: Mapped[str] = mapped_column(String(300), default="")
    mastery_level: Mapped[int] = mapped_column(Integer, default=0)  # 0=new/review, 1=learning, 2=mastered
    review_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    lesson: Mapped["Lesson"] = relationship(back_populates="flashcards")


class CacheEntry(Base):
    """Persistent DB cache for YouTube searches, topic plans & transcripts (saves quota across restarts)."""

    __tablename__ = "cache_entries"

    key: Mapped[str] = mapped_column(String(400), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON, nullable=False)
    expires_at: Mapped[float] = mapped_column(Float, nullable=False, index=True)
