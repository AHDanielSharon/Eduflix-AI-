"""Pydantic v2 schemas for EDUFLIX AI REST API."""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class ApiConfigStatus(BaseModel):
    app_name: str
    gemini_configured: bool
    gemini_model: str
    youtube_configured: bool
    web_search_configured: bool
    database_type: str
    live_mode_available: bool
    demo_mode_available: bool = True
    scoring_weights: dict[str, float]
    missing_keys: list[str]
    message: str


class TopicAnalyseRequest(BaseModel):
    topic: str = Field(..., min_length=2, max_length=300)
    use_demo: bool = False


class SubtopicSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str | None = None
    order_index: int
    title: str
    description: str = ""
    difficulty: str = "beginner"
    search_query: str = ""
    key_concepts: list[str] = Field(default_factory=list)
    is_covered: bool = False


class VideoDiscoverRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=300)
    max_results: int = Field(default=5, ge=1, le=10)
    use_demo: bool = False


class VideoCandidateSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str | None = None
    subtopic_title: str
    video_id: str
    title: str
    channel_name: str = ""
    url: str
    thumbnail_url: str = ""
    duration_seconds: int = 0
    description: str = ""
    language: str = "en"
    source_type: str = "youtube"
    embeddable: bool = True
    has_transcript: bool = False
    transcript_excerpt: str = ""
    status: str = "needs_review"
    rejection_reason: str = ""
    score_total: float = 0.0
    score_breakdown: dict[str, Any] = Field(default_factory=dict)
    evaluation_notes: str = ""
    accuracy_disclaimer: str = ""


class LessonSegmentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    order_index: int
    subtopic_title: str
    chapter_title: str
    difficulty: str = "beginner"
    video_id: str
    video_title: str
    channel_name: str = ""
    video_url: str
    thumbnail_url: str = ""
    source_type: str = "youtube"
    embeddable: bool = True
    start_seconds: int = 0
    end_seconds: int = 0
    duration_seconds: int = 0
    summary: str = ""
    key_points: list[str] = Field(default_factory=list)
    transcript_snippet: str = ""
    relevance_score: float = 0.0
    score_breakdown: dict[str, Any] = Field(default_factory=dict)
    selection_status: str = "selected"
    transition_note: str = ""
    is_demo: bool = False


class LessonSummarySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    topic: str
    title: str
    summary: str
    difficulty_range: str
    video_language: str = "en"
    total_duration_seconds: int
    segment_count: int = 0
    is_demo: bool
    mode: str
    coverage_verified: bool
    created_at: datetime


class LessonDetailSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    topic: str
    title: str
    summary: str
    source_notes_text: str = ""
    difficulty_range: str
    video_language: str = "en"
    total_duration_seconds: int
    is_demo: bool
    mode: str
    coverage_verified: bool
    coverage_report: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    created_at: datetime
    subtopics: list[SubtopicSchema] = Field(default_factory=list)
    segments: list[LessonSegmentSchema] = Field(default_factory=list)
    candidates: list[VideoCandidateSchema] = Field(default_factory=list)


class GenerateLessonRequest(BaseModel):
    topic: str = Field(..., min_length=2, max_length=300)
    mode: str = Field(default="auto", pattern="^(auto|live|demo)$")
    language: str = Field(default="en", pattern="^(en|hi|ta|kn|te|ml)$")


class PipelineJobSchema(BaseModel):
    lesson: LessonDetailSchema | None = None
    model_config = ConfigDict(from_attributes=True)
    id: str
    topic: str
    mode: str
    language: str = "en"
    status: str
    stage: str
    stage_label: str
    progress_pct: int
    lesson_id: str | None = None
    error_message: str | None = None
    logs: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class VideoAnalyseRequest(BaseModel):
    subtopic_title: str
    topic: str
    candidates: list[dict[str, Any]]


class FallbackLessonContext(BaseModel):
    topic: str = ""
    title: str = ""
    summary: str = ""
    source_notes_text: str = ""
    video_language: str = "en"
    is_demo: bool = False
    segments: list[dict[str, Any]] = Field(default_factory=list)
    chat_history: list[dict[str, str]] = Field(default_factory=list)


class TutorAskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    chapter_index: int | None = None
    quick_action: str | None = None
    fallback_context: FallbackLessonContext | None = None


class ChatMessageSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    role: str
    content: str
    chapter_context: str = ""
    is_demo: bool = False
    created_at: datetime


class LessonNotesSchema(BaseModel):
    lesson_id: str
    content: dict[str, Any]
    markdown: str
    is_demo: bool = False
    updated_at: datetime | None = None


class QuizSetSchema(BaseModel):
    lesson_id: str
    mcqs: list[dict[str, Any]]
    short_answers: list[dict[str, Any]]
    is_demo: bool = False
    updated_at: datetime | None = None


class BookmarkCreateRequest(BaseModel):
    segment_id: str = ""
    chapter_index: int = 0
    chapter_title: str = ""
    timestamp_seconds: int = Field(default=0, ge=0)
    note: str = Field(default="", max_length=1000)


class BookmarkSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    lesson_id: str
    segment_id: str
    chapter_index: int
    chapter_title: str
    timestamp_seconds: int
    note: str
    created_at: datetime


class FlashcardCreateRequest(BaseModel):
    front: str = Field(..., min_length=2, max_length=600)
    back: str = Field(..., min_length=2, max_length=2000)
    chapter: str = ""


class FlashcardReviewRequest(BaseModel):
    got_it: bool


class FlashcardSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    lesson_id: str
    front: str
    back: str
    chapter: str
    mastery_level: int
    review_count: int
    created_at: datetime


class SwapVideoRequest(BaseModel):
    video_id: str | None = None  # Optional specific candidate; auto-cycles if omitted
