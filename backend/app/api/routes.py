"""FastAPI REST API routes and real backend lesson-generation pipeline runner."""

import os
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import time
from datetime import datetime, timezone
from typing import Any

from typing import Literal
from pydantic import BaseModel, Field
from fastapi import Response, APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal, get_db
from app.demo_data import DEMO_DISCLOSURE, build_demo_lesson_payload
from app.models import (
    Bookmark,
    ChatMessage,
    Flashcard,
    Lesson,
    LessonNote,
    LessonSegment,
    PipelineJob,
    QuizSet,
    Subtopic,
    VideoCandidate,
)
from app.modules.ai_tutor import answer_student_question
from app.modules.fast_ranker import instant_rank_candidates
from app.modules.flashcards_generator import generate_lesson_flashcards
from app.modules.language_utils import get_language_name, normalize_lang_code
from app.modules.lesson_sequencer import sequence_lesson
from app.modules.notes_generator import generate_lesson_notes, notes_to_markdown
from app.modules.notes_parser import (
    analyse_uploaded_notes,
    compute_target_chapters,
    extract_notes_with_metadata,
)
from app.modules.quiz_generator import generate_lesson_quiz
from app.modules.rate_limiter import enforce_rate_limit
from app.modules.revision_video_generator import generate_revision_video_storyboard
from app.modules.relevance_analyser import analyse_candidates
from app.modules.search_engine import discover_sources_for_subtopic
from app.modules.segment_selector import select_best_segment
from app.modules.topic_analyser import analyse_topic
from app.modules.transcript_service import fetch_transcript
from app.schemas import (
    ApiConfigStatus,
    BookmarkCreateRequest,
    BookmarkSchema,
    ChatMessageSchema,
    FlashcardCreateRequest,
    FlashcardReviewRequest,
    FlashcardSchema,
    GenerateLessonRequest,
    LessonDetailSchema,
    LessonNotesSchema,
    LessonSummarySchema,
    PipelineJobSchema,
    QuizSetSchema,
    SwapVideoRequest,
    TopicAnalyseRequest,
    TutorAskRequest,
    VideoAnalyseRequest,
    VideoDiscoverRequest,
)

router = APIRouter(prefix="/api")


def _update_job(
    job_id: str,
    *,
    status: str | None = None,
    stage: str | None = None,
    stage_label: str | None = None,
    progress_pct: int | None = None,
    log_message: str | None = None,
    lesson_id: str | None = None,
    error_message: str | None = None,
) -> None:
    db = SessionLocal()
    try:
        job = db.get(PipelineJob, job_id)
        if not job:
            return
        if status is not None:
            job.status = status
        if stage is not None:
            job.stage = stage
        if stage_label is not None:
            job.stage_label = stage_label
        if progress_pct is not None:
            job.progress_pct = progress_pct
        if lesson_id is not None:
            job.lesson_id = lesson_id
        if error_message is not None:
            job.error_message = error_message
        if log_message:
            current_logs = list(job.logs or [])
            current_logs.append(
                {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "stage": stage or job.stage,
                    "message": log_message,
                }
            )
            job.logs = current_logs
        db.commit()
    finally:
        db.close()


def _save_demo_lesson(db: Session, payload: dict[str, Any], language: str = "en") -> Lesson:
    total_dur = sum(int(s.get("duration_seconds", 0)) for s in payload["segments"])
    lesson = Lesson(
        topic=payload["topic"],
        title=payload["title"],
        summary=payload["summary"],
        difficulty_range=payload.get("difficulty_range", "Beginner to Advanced"),
        video_language=normalize_lang_code(language),
        total_duration_seconds=total_dur,
        is_demo=True,
        mode="demo",
        coverage_verified=True,
        coverage_report={
            "total_subtopics": len(payload["subtopics"]),
            "covered_count": len(payload["subtopics"]),
            "missing_subtopics": [],
        },
        warnings=[DEMO_DISCLOSURE],
    )
    db.add(lesson)
    db.flush()

    for sub in payload["subtopics"]:
        db.add(Subtopic(lesson_id=lesson.id, **sub))

    for cand in payload["candidates"]:
        db.add(VideoCandidate(lesson_id=lesson.id, **cand))

    for seg in payload["segments"]:
        db.add(LessonSegment(lesson_id=lesson.id, **seg))

    md = notes_to_markdown(payload["topic"], payload["notes_content"], is_demo=True)
    db.add(
        LessonNote(
            lesson_id=lesson.id,
            content=payload["notes_content"],
            markdown=md,
            is_demo=True,
        )
    )
    db.add(
        QuizSet(
            lesson_id=lesson.id,
            mcqs=payload["mcqs"],
            short_answers=payload["short_answers"],
            is_demo=True,
        )
    )
    db.commit()
    db.refresh(lesson)
    return lesson


def _run_pipeline_job(job_id: str, topic: str, requested_mode: str, language: str) -> None:
    settings = get_settings()
    live_ready = settings.has_gemini and settings.has_youtube

    # Determine honest execution mode
    if requested_mode == "demo":
        use_demo = True
    elif requested_mode == "live":
        use_demo = False
    else:
        use_demo = not live_ready

    if requested_mode == "live" and not live_ready:
        missing = []
        if not settings.has_gemini:
            missing.append("GEMINI_API_KEY")
        if not settings.has_youtube:
            missing.append("YOUTUBE_API_KEY")
        _update_job(
            job_id,
            status="failed",
            stage="failed",
            stage_label="Missing API Keys",
            error_message=f"Live mode requires {', '.join(missing)} configured in backend/.env.",
            log_message=f"Live mode aborted: missing {', '.join(missing)}.",
        )
        return

    try:
        if use_demo:
            stages = [
                ("understanding_topic", "Understanding topic", 18, "Loading clearly labelled Demonstration Mode curriculum blueprint..."),
                ("searching_sources", "Searching educational sources", 35, "Skipping live YouTube API call (Demo Mode active; sample sources loaded)."),
                ("analysing_content", "Analysing video content", 52, "Loading illustrative sample transcripts & metadata."),
                ("checking_relevance", "Checking relevance", 68, "Applying illustrative weighted scoring breakdown (35/25/20/10/10)."),
                ("selecting_segments", "Selecting useful segments", 80, "Selecting sample chapter start/end timestamps."),
                ("arranging_lesson", "Arranging lesson", 92, "Ordering concepts from beginner fundamentals to advanced specifics."),
                ("preparing_player", "Preparing player", 98, "Saving demonstration lesson, study notes, and quiz to SQLite database."),
            ]
            for st_key, st_label, pct, msg in stages:
                _update_job(
                    job_id,
                    status="running",
                    stage=st_key,
                    stage_label=st_label,
                    progress_pct=pct,
                    log_message=msg,
                )
                time.sleep(0.25)

            payload = build_demo_lesson_payload(topic)
            db = SessionLocal()
            try:
                lesson = _save_demo_lesson(db, payload, language=language)
                lesson_id = lesson.id
            finally:
                db.close()

            _update_job(
                job_id,
                status="completed",
                stage="completed",
                stage_label="Lesson ready (Demo Mode)",
                progress_pct=100,
                lesson_id=lesson_id,
                log_message="Demonstration lesson saved. Configure API keys in backend/.env for live AI & YouTube research.",
            )
            return

        # -------- INSTANT SINGLE-ROUND LIVE TURBO PIPELINE (NO 22s GEMINI WAIT!) --------
        lang_code = normalize_lang_code(language)
        lang_name = get_language_name(lang_code)
        clean_topic = topic.strip()

        _update_job(
            job_id,
            status="running",
            stage="understanding_topic",
            stage_label="Understanding topic",
            progress_pct=20,
            log_message=f"Instant-planning '{clean_topic}' ({lang_name} videos only, skipping slow LLM pre-wait)...",
        )

        # Build instant topic query & fetch top 10 embeddable videos in ONE YouTube round-trip!
        base_query = (
            f"{clean_topic} explained"
            if lang_code == "en"
            else f"{clean_topic} explained in {lang_name}"
        )
        _update_job(
            job_id,
            stage="searching_sources",
            stage_label="Searching educational sources",
            progress_pct=45,
            log_message=f"Searching YouTube once for top {lang_name} videos matching '{clean_topic}'...",
        )
        candidates = discover_sources_for_subtopic(
            subtopic_title=clean_topic,
            search_query=base_query,
            max_results=10,
            language=lang_code,
        )["videos"]

        _update_job(
            job_id,
            stage="checking_relevance",
            stage_label="Checking relevance",
            progress_pct=72,
            log_message=f"Scoring {len(candidates)} candidates in milliseconds for strict {lang_name} language & relevance...",
        )
        ranked = instant_rank_candidates(
            topic=clean_topic,
            subtopic_title=clean_topic,
            subtopic_concepts=[clean_topic],
            candidates=candidates,
            already_selected_ids=set(),
            target_language=lang_code,
        )

        # Pick top 4 unique non-rejected videos (strictly same language)
        chosen = [c for c in ranked if c["status"] != "rejected"][:4]
        stage_labels = [
            ("Core Introduction", "beginner", "Start here to build a clear foundation."),
            ("Step-by-Step Mechanism", "intermediate", "Understand how the process works in detail."),
            ("Deep Explanation & Examples", "intermediate", "Strengthen your understanding with clear visual explanations."),
            ("Key Takeaways & Exam Review", "advanced", "Lock in the key concepts for full marks."),
        ]

        subtopics: list[dict[str, Any]] = []
        selected_segments: list[dict[str, Any]] = []
        for idx, best in enumerate(chosen, start=1):
            label, diff, desc = stage_labels[idx - 1]
            ch_title = f"{label}: {clean_topic}"
            dur = int(best.get("duration_seconds") or 0)
            end_sec = min(dur, 480) if dur > 0 else 240
            subtopics.append(
                {
                    "order_index": idx,
                    "title": ch_title,
                    "description": desc,
                    "difficulty": diff,
                    "search_query": base_query,
                    "key_concepts": [clean_topic],
                    "is_covered": True,
                }
            )
            selected_segments.append(
                {
                    "order_index": idx,
                    "subtopic_title": ch_title,
                    "chapter_title": best["title"][:90],
                    "difficulty": diff,
                    "video_id": best["video_id"],
                    "video_title": best["title"],
                    "channel_name": best.get("channel_name", ""),
                    "video_url": best["url"],
                    "thumbnail_url": best.get("thumbnail_url", ""),
                    "source_type": best.get("source_type", "youtube"),
                    "embeddable": best.get("embeddable", True),
                    "start_seconds": 0,
                    "end_seconds": end_sec,
                    "duration_seconds": max(1, end_sec),
                    "summary": desc,
                    "key_points": [clean_topic, f"Language: {lang_name}", f"Source: {best.get('channel_name', '')}"],
                    "transcript_snippet": (best.get("description") or "")[:500],
                    "relevance_score": best.get("score_total", 0.0),
                    "score_breakdown": best.get("score_breakdown", {}),
                    "selection_status": best.get("status", "needs_review"),
                    "is_demo": False,
                }
            )

        warnings: list[str] = []
        if not chosen:
            warnings.append(
                f"No embeddable {lang_name} videos passed strict language & relevance checks for '{clean_topic}'."
            )

        sequenced = sequence_lesson(subtopics, selected_segments)
        _update_job(
            job_id,
            stage="preparing_player",
            stage_label="Preparing player",
            progress_pct=96,
            log_message="Saving instant lesson to database...",
        )
        db = SessionLocal()
        try:
            lesson = Lesson(
                topic=clean_topic,
                title=f"{clean_topic} — Complete Guided Lesson",
                summary=f"Instant curated {lang_name} video lesson covering {clean_topic} from core basics to exam review.",
                difficulty_range="Beginner to Advanced",
                video_language=lang_code,
                total_duration_seconds=sequenced["total_duration_seconds"],
                is_demo=False,
                mode="live" if chosen else "partial",
                coverage_verified=bool(chosen),
                coverage_report=sequenced["coverage_report"],
                warnings=warnings,
            )
            db.add(lesson)
            db.flush()
            for sub in subtopics:
                db.add(Subtopic(lesson_id=lesson.id, **sub))
            for cand in ranked:
                db.add(
                    VideoCandidate(
                        lesson_id=lesson.id,
                        subtopic_title=cand["subtopic_title"],
                        video_id=cand["video_id"],
                        title=cand["title"],
                        channel_name=cand.get("channel_name", ""),
                        url=cand["url"],
                        thumbnail_url=cand.get("thumbnail_url", ""),
                        duration_seconds=cand.get("duration_seconds", 0),
                        description=cand.get("description", ""),
                        language=cand.get("language", lang_code),
                        source_type=cand.get("source_type", "youtube"),
                        embeddable=cand.get("embeddable", True),
                        has_transcript=cand.get("has_transcript", False),
                        transcript_excerpt=cand.get("transcript_excerpt", ""),
                        status=cand.get("status", "needs_review"),
                        rejection_reason=cand.get("rejection_reason", ""),
                        score_total=cand.get("score_total", 0.0),
                        score_breakdown=cand.get("score_breakdown", {}),
                        evaluation_notes=cand.get("evaluation_notes", ""),
                        accuracy_disclaimer=cand.get("accuracy_disclaimer", ""),
                    )
                )
            for seg in sequenced["segments"]:
                db.add(LessonSegment(lesson_id=lesson.id, **seg))
            db.commit()
            lesson_id = lesson.id
        finally:
            db.close()

        _update_job(
            job_id,
            status="completed",
            stage="completed",
            stage_label="Lesson ready",
            progress_pct=100,
            lesson_id=lesson_id,
            log_message=f"Instant lesson ready! {len(selected_segments)} {lang_name} videos loaded.",
        )
    except Exception as exc:
        _update_job(
            job_id,
            status="failed",
            stage="failed",
            stage_label="Generation failed",
            error_message=str(exc),
            log_message=f"Pipeline error: {type(exc).__name__}: {exc}",
        )


def _execute_turbo_live_plan(
    job_id: str,
    topic: str,
    plan: dict[str, Any],
    lang_code: str,
    source_note_warning: str | None = None,
    source_notes_text: str = "",
) -> None:
    """
    Ultra-fast live YouTube discovery + instant (<2ms) strict-language ranking.
    Eliminates slow per-video transcript blocking and 10+ redundant LLM calls so lessons open in seconds.
    """
    lang_name = get_language_name(lang_code)
    warnings: list[str] = []
    if source_note_warning:
        warnings.append(source_note_warning)

    if plan.get("fallback_sections"):
        sections = ", ".join(map(str, plan["fallback_sections"]))
        warnings.append(
            f"AI planning was unavailable for section(s) {sections}. "
            "We used headings and excerpts from your notes for those sections. "
            "Some topics may be missing. The extracted text is available below."
        )
    if "[Visual annotations unavailable on this page]" in source_notes_text:
        warnings.append("Some diagrams could not be read. The lesson uses the printed text on those pages.")
    subtopics = plan.get("subtopics", [])
    if not subtopics:
        raise RuntimeError("No topics could be extracted to build a lesson.")

    _update_job(
        job_id,
        stage="searching_sources",
        stage_label="Searching educational sources",
        progress_pct=35,
        log_message=f"Turbo-searching YouTube in parallel across {len(subtopics)} chapters ({lang_name} videos only)...",
    )
    raw_by_subtopic: dict[str, list[dict[str, Any]]] = {}

    def _search_one(sub: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
        try:
            res = discover_sources_for_subtopic(
                subtopic_title=sub["title"],
                search_query=sub.get("search_query", f"{topic} {sub['title']} explained"),
                max_results=6,
                language=lang_code,
            )
            return sub["title"], res["videos"]
        except Exception:
            return sub["title"], []

    with ThreadPoolExecutor(max_workers=min(8, max(2, len(subtopics)))) as pool:
        futures = [pool.submit(_search_one, sub) for sub in subtopics]
        for fut in as_completed(futures):
            try:
                sub_title, vids = fut.result()
                raw_by_subtopic[sub_title] = vids
            except Exception:
                pass

    total_found = sum(len(v) for v in raw_by_subtopic.values())
    _update_job(
        job_id,
        stage="checking_relevance",
        stage_label="Checking relevance",
        progress_pct=70,
        log_message=f"Found {total_found} {lang_name} candidates. Applying instant strict-language & relevance ranking...",
    )

    all_candidates: list[dict[str, Any]] = []
    chosen_per_subtopic: dict[str, dict[str, Any]] = {}
    used_video_ids: set[str] = set()

    for sub in subtopics:
        sub_title = sub["title"]
        ranked = instant_rank_candidates(
            topic="" if source_notes_text else topic,
            subtopic_title=sub_title,
            subtopic_concepts=sub.get("key_concepts", []),
            candidates=raw_by_subtopic.get(sub_title, []),
            already_selected_ids=used_video_ids,
            target_language=lang_code,
        )
        all_candidates.extend(ranked)

        best = None
        for ev in ranked:
            if ev["status"] == "selected" and ev["video_id"] not in used_video_ids:
                best = ev
                break
        if not best:
            for ev in ranked:
                if (
                    ev["status"] != "rejected"
                    and ev["score_total"] >= 52.0
                    and ev["video_id"] not in used_video_ids
                ):
                    best = ev
                    break
        if not best:
            for ev in ranked:
                if ev["status"] != "rejected" and ev["score_total"] >= 52.0:
                    best = ev
                    break

        if best:
            chosen_per_subtopic[sub_title] = best
            used_video_ids.add(best["video_id"])

    def broader_matches(sub):
        sub_title = sub["title"]
        fallback_terms = sub_title if source_notes_text else " ".join(sub_title.split()[:3])
        fb_query = f"{fallback_terms} lecture tutorial" if lang_code == "en" else f"{fallback_terms} lecture in {lang_name}"
        try:
            fb_vids = discover_sources_for_subtopic(
                subtopic_title=sub_title,
                search_query=fb_query,
                max_results=4,
                language=lang_code,
            )["videos"]
            fb_ranked = instant_rank_candidates(
                topic="" if source_notes_text else topic,
                subtopic_title=sub_title,
                subtopic_concepts=sub.get("key_concepts", []),
                candidates=fb_vids,
                already_selected_ids=used_video_ids,
                target_language=lang_code,
            )
            return fb_ranked
        except Exception:
            return []

    missing = [sub for sub in subtopics if sub["title"] not in chosen_per_subtopic]
    with ThreadPoolExecutor(max_workers=6) as pool:
        matches = list(pool.map(broader_matches, missing))
    for sub, ranked in zip(missing, matches):
        sub_title = sub["title"]
        all_candidates.extend(ranked)
        best = next((ev for ev in ranked if ev["status"] != "rejected" and ev["score_total"] >= 52), None)
        if best:
            chosen_per_subtopic[sub_title] = best
            used_video_ids.add(best["video_id"])

    _update_job(
        job_id,
        stage="selecting_segments",
        stage_label="Selecting useful segments",
        progress_pct=84,
        log_message="Preparing focused chapter playback windows...",
    )
    selected_segments: list[dict[str, Any]] = []
    for sub in subtopics:
        sub_title = sub["title"]
        best = chosen_per_subtopic.get(sub_title)
        if not best:
            continue
        dur = int(best.get("duration_seconds") or 0)
        end_sec = min(dur, 480) if dur > 0 else 240
        selected_segments.append(
            {
                "order_index": sub["order_index"],
                "subtopic_title": sub_title,
                "chapter_title": sub_title,
                "difficulty": sub.get("difficulty", "intermediate"),
                "video_id": best["video_id"],
                "video_title": best["title"],
                "channel_name": best.get("channel_name", ""),
                "video_url": best["url"],
                "thumbnail_url": best.get("thumbnail_url", ""),
                "source_type": best.get("source_type", "youtube"),
                "embeddable": best.get("embeddable", True),
                "start_seconds": 0,
                "end_seconds": end_sec,
                "duration_seconds": max(1, end_sec),
                "summary": sub.get("description") or f"Focused {lang_name} video covering {sub_title}.",
                "key_points": sub.get("key_concepts") or [],
                "transcript_snippet": (best.get("description") or "")[:500],
                "relevance_score": best.get("score_total", 0.0),
                "score_breakdown": best.get("score_breakdown", {}),
                "selection_status": best.get("status", "needs_review"),
                "is_demo": False,
            }
        )

    _update_job(
        job_id,
        stage="arranging_lesson",
        stage_label="Arranging lesson",
        progress_pct=92,
        log_message="Ordering chapters from basics to mastery & verifying coverage...",
    )
    sequenced = sequence_lesson(subtopics, selected_segments)
    if not sequenced["coverage_verified"]:
        missing = sequenced["coverage_report"].get("missing_subtopics", [])
        if missing:
            warnings.append(f"{len(missing)} topics have YouTube search links instead of verified {lang_name} videos. See Lesson Chapters.")

    _update_job(
        job_id,
        stage="preparing_player",
        stage_label="Preparing player",
        progress_pct=97,
        log_message="Saving lesson to database...",
    )
    db = SessionLocal()
    try:
        lesson = Lesson(
            topic=topic,
            title=plan.get("lesson_title", topic),
            summary=plan.get("summary", ""),
            source_notes_text=source_notes_text or "",
            difficulty_range=plan.get("difficulty_range", "Beginner to Advanced"),
            video_language=lang_code,
            total_duration_seconds=sequenced["total_duration_seconds"],
            is_demo=False,
            mode="live" if sequenced["coverage_verified"] else "partial",
            coverage_verified=sequenced["coverage_verified"],
            coverage_report=sequenced["coverage_report"],
            warnings=warnings,
        )
        db.add(lesson)
        db.flush()

        for sub in subtopics:
            db.add(
                Subtopic(
                    lesson_id=lesson.id,
                    order_index=sub["order_index"],
                    title=sub["title"],
                    description=sub.get("description", ""),
                    difficulty=sub.get("difficulty", "beginner"),
                    search_query=sub.get("search_query", ""),
                    key_concepts=sub.get("key_concepts", []),
                    is_covered=sub.get("is_covered", False),
                )
            )

        for cand in all_candidates:
            db.add(
                VideoCandidate(
                    lesson_id=lesson.id,
                    subtopic_title=cand["subtopic_title"],
                    video_id=cand["video_id"],
                    title=cand["title"],
                    channel_name=cand.get("channel_name", ""),
                    url=cand["url"],
                    thumbnail_url=cand.get("thumbnail_url", ""),
                    duration_seconds=cand.get("duration_seconds", 0),
                    description=cand.get("description", ""),
                    language=cand.get("language", lang_code),
                    source_type=cand.get("source_type", "youtube"),
                    embeddable=cand.get("embeddable", True),
                    has_transcript=cand.get("has_transcript", False),
                    transcript_excerpt=cand.get("transcript_excerpt", ""),
                    status=cand.get("status", "needs_review"),
                    rejection_reason=cand.get("rejection_reason", ""),
                    score_total=cand.get("score_total", 0.0),
                    score_breakdown=cand.get("score_breakdown", {}),
                    evaluation_notes=cand.get("evaluation_notes", ""),
                    accuracy_disclaimer=cand.get("accuracy_disclaimer", ""),
                )
            )

        for seg in sequenced["segments"]:
            db.add(LessonSegment(lesson_id=lesson.id, **seg))

        db.commit()
        lesson_id = lesson.id
    finally:
        db.close()

    _update_job(
        job_id,
        status="completed",
        stage="completed",
        stage_label="Lesson ready",
        progress_pct=100,
        lesson_id=lesson_id,
        log_message=f"Ready! {len(sequenced['segments'])} focused {lang_name} videos sequenced in turbo mode.",
    )


def _run_notes_pipeline_job(
    job_id: str,
    filename: str,
    notes_meta: dict[str, Any],
    language: str,
) -> None:
    settings = get_settings()
    lang_code = normalize_lang_code(language)
    try:
        if "pdf_bytes" in notes_meta:
            _update_job(job_id, stage="reading_pdf", stage_label="Reading text, scans and diagrams",
                        progress_pct=10, log_message="Reading all PDF pages, including visual material.")
            notes_meta = extract_notes_with_metadata(filename, notes_meta["pdf_bytes"])
        extracted_text = notes_meta["text"]
        unit_count = notes_meta["unit_count"]
        unit_label = notes_meta["unit_label"]
        char_count = notes_meta["char_count"]
        est_chapters = compute_target_chapters(char_count, unit_count)
        if not (settings.has_gemini and settings.has_youtube):
            payload = build_demo_lesson_payload(f"Notes: {filename}")
            db = SessionLocal()
            try:
                lesson = _save_demo_lesson(db, payload, language=lang_code)
                lesson_id = lesson.id
            finally:
                db.close()
            _update_job(
                job_id,
                status="completed",
                stage="completed",
                stage_label="Lesson ready (Demo Mode)",
                progress_pct=100,
                lesson_id=lesson_id,
                log_message="API keys missing; loaded clearly labelled demonstration lesson.",
            )
            return

        _update_job(
            job_id,
            status="running",
            stage="understanding_topic",
            stage_label="Understanding topic",
            progress_pct=15,
            log_message=(
                f"Detected {unit_count} {unit_label}(s), {char_count:,} chars in '{filename}'. "
                f"Scaling dynamically to ~{est_chapters} exam-critical chapters in parallel chunks..."
            ),
        )
        plan = analyse_uploaded_notes(
            extracted_text,
            filename=filename,
            language=lang_code,
            unit_count=unit_count,
        )
        chunks_used = plan.get("chunks_processed", 1)
        actual_count = len(plan.get("subtopics", []))
        _update_job(
            job_id,
            progress_pct=28,
            log_message=(
                f"Analyzed {chunks_used} parallel chunk(s) -> extracted {actual_count} focused, "
                f"deduplicated chapters covering '{filename}'."
            ),
        )
        _execute_turbo_live_plan(
            job_id=job_id,
            topic=plan.get("lesson_title", filename),
            plan=plan,
            lang_code=lang_code,
            source_notes_text=extracted_text,
        )
    except Exception as exc:
        _update_job(
            job_id,
            status="failed",
            stage="failed",
            stage_label="Notes analysis failed",
            error_message=str(exc),
            log_message=f"Notes pipeline error: {type(exc).__name__}: {exc}",
        )


@router.get("/config/status", response_model=ApiConfigStatus)
def get_config_status():
    settings = get_settings()
    missing: list[str] = []
    if not settings.has_gemini:
        missing.append("GEMINI_API_KEY")
    if not settings.has_youtube:
        missing.append("YOUTUBE_API_KEY")

    live_available = settings.has_gemini and settings.has_youtube
    db_type = "postgresql" if "postgres" in settings.database_url.lower() else "sqlite"

    if live_available:
        msg = "Live AI research and YouTube discovery are configured and ready."
    else:
        msg = (
            f"Missing {', '.join(missing)}. Live research is unavailable; "
            "Demonstration Mode with clearly labelled sample data is enabled."
        )

    return ApiConfigStatus(
        app_name=settings.app_name,
        gemini_configured=settings.has_gemini,
        gemini_model=settings.gemini_model,
        youtube_configured=settings.has_youtube,
        web_search_configured=settings.has_web_search,
        database_type=db_type,
        live_mode_available=live_available,
        demo_mode_available=True,
        scoring_weights=settings.scoring_weights,
        missing_keys=missing,
        message=msg,
    )


@router.post("/topics/analyse")
def api_analyse_topic(req: TopicAnalyseRequest):
    settings = get_settings()
    if req.use_demo or not settings.has_gemini:
        demo = build_demo_lesson_payload(req.topic)
        return {
            "is_demo": True,
            "lesson_title": demo["title"],
            "summary": demo["summary"],
            "difficulty_range": demo["difficulty_range"],
            "subtopics": demo["subtopics"],
            "notice": DEMO_DISCLOSURE if not settings.has_gemini else "Demonstration mode requested.",
        }
    return {"is_demo": False, **analyse_topic(req.topic)}


@router.post("/videos/discover")
def api_discover_videos(req: VideoDiscoverRequest):
    settings = get_settings()
    if req.use_demo or not settings.has_youtube:
        demo = build_demo_lesson_payload(req.query)
        return {
            "is_demo": True,
            "videos": demo["candidates"][: req.max_results],
            "notice": "YOUTUBE_API_KEY not configured; returning clearly labelled sample items.",
        }
    return {
        "is_demo": False,
        **discover_sources_for_subtopic(req.query, req.query, max_results=req.max_results),
    }


@router.post("/videos/analyse")
def api_analyse_videos(req: VideoAnalyseRequest):
    evaluated = analyse_candidates(
        topic=req.topic,
        subtopic_title=req.subtopic_title,
        subtopic_concepts=[],
        candidates=req.candidates,
    )
    return {"candidates": evaluated}


@router.post("/lessons/generate", response_model=PipelineJobSchema)
def api_generate_lesson(req: GenerateLessonRequest, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(request, "generate_lesson", max_requests=12, window_seconds=60)
    job = PipelineJob(
        topic=req.topic.strip(),
        mode=req.mode,
        language=normalize_lang_code(req.language),
        status="queued",
        stage="queued",
        stage_label="Queued",
        progress_pct=2,
        logs=[
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "stage": "queued",
                "message": f"Lesson generation job queued for '{req.topic.strip()}' (videos: {get_language_name(req.language)}).",
            }
        ],
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    if os.environ.get("VERCEL"):
        # Serverless functions freeze background threads after response, so run synchronously on Vercel
        _run_pipeline_job(job.id, req.topic.strip(), req.mode, req.language)
        db.expire_all()
        job = db.get(PipelineJob, job.id)
        return job

    worker = threading.Thread(
        target=_run_pipeline_job,
        args=(job.id, req.topic.strip(), req.mode, req.language),
        daemon=True,
    )
    worker.start()
    return job


@router.get("/notes/first-videos")
def first_videos(request: Request, subject: str, language: str = "en"):
    """Offer ranked matches for the first heading while the full plan is built."""
    enforce_rate_limit(request, "first_videos", max_requests=24, window_seconds=60)
    if not 4 <= len(subject) <= 140:
        raise HTTPException(422, "Provide a short heading.")
    lang = normalize_lang_code(language)
    try:
        results = discover_sources_for_subtopic(
            subtopic_title=subject, search_query=f"{subject} explained",
            max_results=6, language=lang,
        )
    except Exception:
        return []
    ranked = instant_rank_candidates("", subject, [], results["videos"], target_language=lang)
    return [{"id": v["video_id"], "title": v["title"], "channel": v["channel_name"]}
            for v in ranked if v["status"] == "selected"][:3]


@router.post("/notes/read-images")
def read_images(request: Request, files: list[UploadFile] = File(...), diagrams_only: bool = Form(False)):
    from google.genai import types
    from app.modules.lesson_media import transcribe

    enforce_rate_limit(request, "read_images", max_requests=45, window_seconds=60)
    if not 1 <= len(files) <= 4:
        raise HTTPException(400, "Send one to four pages at a time.")
    parts = []
    for file in files:
        if file.content_type not in ("image/jpeg", "image/png", "image/webp"):
            raise HTTPException(415, "Use JPEG, PNG or WebP photos.")
        data = file.file.read(3500001)
        if len(data) > 3500000:
            raise HTTPException(413, "Reduce the photo size and retry.")
        parts.append(types.Part.from_bytes(data=data, mime_type=file.content_type))
    try:
        return {"pages": transcribe(parts, len(parts), diagrams_only=diagrams_only)}
    except ValueError as exc:
        raise HTTPException(422, "Could not read the handwriting clearly. Try a brighter, sharper photo.") from exc
    except Exception as exc:
        raise HTTPException(503, "The image reader is temporarily unavailable. Retry in a moment.") from exc


@router.post("/lessons/generate-from-notes", response_model=PipelineJobSchema)
def api_generate_from_notes(
    request: Request,
    file: UploadFile = File(...),
    language: str = Form("en"),
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request, "generate_from_notes", max_requests=6, window_seconds=60)
    raw_bytes = file.file.read()
    filename = file.filename or "uploaded_notes"
    if filename.lower().endswith(".pdf"):
        from app.modules.notes_parser import MAX_FILE_SIZE_BYTES
        if not raw_bytes or len(raw_bytes) > MAX_FILE_SIZE_BYTES:
            raise HTTPException(status_code=400, detail="Upload a nonempty PDF up to 35 MB.")
        notes_meta = {"pdf_bytes": raw_bytes}
    else:
        try:
            notes_meta = extract_notes_with_metadata(filename, raw_bytes)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    lang_code = normalize_lang_code(language)
    job = PipelineJob(
        topic=f"Notes: {filename}",
        mode="live" if (get_settings().has_gemini and get_settings().has_youtube) else "demo",
        language=lang_code,
        status="queued",
        stage="queued",
        stage_label="Queued",
        progress_pct=5,
        logs=[
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "stage": "queued",
                "message": f"Preparing {filename} for {get_language_name(lang_code)} lessons.",
            }
        ],
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    if os.environ.get("VERCEL"):
        _run_notes_pipeline_job(job.id, filename, notes_meta, lang_code)
        db.expire_all()
        job = db.get(PipelineJob, job.id)
        result = PipelineJobSchema.model_validate(job)
        if job.lesson_id:
            result.lesson = LessonDetailSchema.model_validate(db.get(Lesson, job.lesson_id))
        return result

    worker = threading.Thread(
        target=_run_notes_pipeline_job,
        args=(job.id, filename, notes_meta, lang_code),
        daemon=True,
    )
    worker.start()
    return job


@router.get("/jobs/{job_id}", response_model=PipelineJobSchema)
def api_get_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(PipelineJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job


@router.get("/lessons", response_model=list[LessonSummarySchema])
def api_list_lessons(db: Session = Depends(get_db)):
    lessons = db.query(Lesson).order_by(desc(Lesson.created_at)).limit(30).all()
    return [
        LessonSummarySchema(
            id=l.id,
            topic=l.topic,
            title=l.title,
            summary=l.summary,
            difficulty_range=l.difficulty_range,
            video_language=l.video_language or "en",
            total_duration_seconds=l.total_duration_seconds,
            segment_count=len(l.segments),
            is_demo=l.is_demo,
            mode=l.mode,
            coverage_verified=l.coverage_verified,
            created_at=l.created_at,
        )
        for l in lessons
    ]


@router.get("/lessons/{lesson_id}", response_model=LessonDetailSchema)
def api_get_lesson(lesson_id: str, db: Session = Depends(get_db)):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    return lesson


@router.delete("/lessons/{lesson_id}")
def api_delete_lesson(lesson_id: str, db: Session = Depends(get_db)):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    db.delete(lesson)
    db.commit()
    return {"deleted": True, "lesson_id": lesson_id}


def _segment_dicts(lesson: Lesson) -> list[dict[str, Any]]:
    return [
        {
            "chapter_title": s.chapter_title,
            "subtopic_title": s.subtopic_title,
            "video_id": s.video_id,
            "video_title": s.video_title,
            "channel_name": s.channel_name,
            "difficulty": s.difficulty,
            "summary": s.summary,
            "key_points": s.key_points or [],
            "transcript_snippet": s.transcript_snippet or "",
        }
        for s in lesson.segments
    ]


@router.get("/lessons/{lesson_id}/chat", response_model=list[ChatMessageSchema])
def api_get_chat(lesson_id: str, db: Session = Depends(get_db)):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    return lesson.chat_messages


@router.post("/lessons/{lesson_id}/ask", response_model=ChatMessageSchema)
def api_ask_tutor(lesson_id: str, req: TutorAskRequest, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(request, "ask_tutor", max_requests=20, window_seconds=60)
    lesson = db.get(Lesson, lesson_id)

    if lesson:
        topic = lesson.topic
        summary = lesson.summary
        is_demo = lesson.is_demo
        source_notes = lesson.source_notes_text or ""
        video_lang = lesson.video_language or "en"
        seg_dicts = _segment_dicts(lesson)
        history = [{"role": m.role, "content": m.content} for m in lesson.chat_messages]
    elif req.fallback_context:
        # Stateless fallback for serverless cold starts (e.g. Vercel /tmp SQLite on a fresh container)
        fb = req.fallback_context
        topic = fb.topic or fb.title or "Lesson"
        summary = fb.summary or ""
        is_demo = fb.is_demo
        source_notes = fb.source_notes_text or ""
        video_lang = fb.video_language or "en"
        seg_dicts = fb.segments or []
        history = fb.chat_history or []
    else:
        raise HTTPException(status_code=404, detail="Lesson not found.")

    # Call Gemini + on-demand transcript fetcher OUTSIDE any DB write transaction
    reply = answer_student_question(
        topic=topic,
        lesson_summary=summary,
        segments=seg_dicts,
        question=req.question,
        chapter_index=req.chapter_index,
        quick_action=req.quick_action,
        chat_history=history,
        is_demo=is_demo,
        source_notes_text=source_notes,
        video_language=video_lang,
    )

    if lesson:
        user_msg = ChatMessage(
            lesson_id=lesson_id,
            role="user",
            content=req.question,
            chapter_context=reply["chapter_context"],
            is_demo=is_demo,
        )
        ai_msg = ChatMessage(
            lesson_id=lesson_id,
            role="assistant",
            content=reply["content"],
            chapter_context=reply["chapter_context"],
            is_demo=reply["is_demo"],
        )
        db.add(user_msg)
        db.add(ai_msg)
        db.commit()
        db.refresh(ai_msg)
        return ai_msg

    # Return stateless response cleanly if this serverless instance didn't have the ephemeral DB row
    import uuid
    return ChatMessageSchema(
        id=str(uuid.uuid4()),
        role="assistant",
        content=reply["content"],
        chapter_context=reply["chapter_context"],
        is_demo=reply["is_demo"],
        created_at=datetime.now(timezone.utc),
    )


@router.get("/lessons/{lesson_id}/notes", response_model=LessonNotesSchema)
def api_get_notes(lesson_id: str, db: Session = Depends(get_db)):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    if not lesson.notes:
        raise HTTPException(status_code=404, detail="Notes not generated yet.")
    return LessonNotesSchema(
        lesson_id=lesson.id,
        content=lesson.notes.content,
        markdown=lesson.notes.markdown,
        is_demo=lesson.notes.is_demo,
        updated_at=lesson.notes.updated_at,
    )


@router.post("/lessons/{lesson_id}/notes/generate", response_model=LessonNotesSchema)
def api_generate_notes(lesson_id: str, db: Session = Depends(get_db)):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    result = generate_lesson_notes(
        topic=lesson.topic,
        lesson_summary=lesson.summary,
        segments=_segment_dicts(lesson),
        source_notes_text=lesson.source_notes_text or "",
        is_demo=lesson.is_demo,
    )
    if lesson.notes:
        lesson.notes.content = result["content"]
        lesson.notes.markdown = result["markdown"]
        lesson.notes.is_demo = result["is_demo"]
    else:
        db.add(
            LessonNote(
                lesson_id=lesson.id,
                content=result["content"],
                markdown=result["markdown"],
                is_demo=result["is_demo"],
            )
        )
    db.commit()
    db.refresh(lesson)
    return LessonNotesSchema(
        lesson_id=lesson.id,
        content=lesson.notes.content,
        markdown=lesson.notes.markdown,
        is_demo=lesson.notes.is_demo,
        updated_at=lesson.notes.updated_at,
    )


@router.get("/lessons/{lesson_id}/quiz", response_model=QuizSetSchema)
def api_get_quiz(lesson_id: str, db: Session = Depends(get_db)):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    if not lesson.quiz_set:
        raise HTTPException(status_code=404, detail="Quiz not generated yet.")
    return QuizSetSchema(
        lesson_id=lesson.id,
        mcqs=lesson.quiz_set.mcqs,
        short_answers=lesson.quiz_set.short_answers,
        is_demo=lesson.quiz_set.is_demo,
        updated_at=lesson.quiz_set.updated_at,
    )


@router.post("/lessons/{lesson_id}/quiz/generate", response_model=QuizSetSchema)
def api_generate_quiz(
    lesson_id: str,
    request: Request,
    fallback: dict[str, Any] | None = None,
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request, "generate_quiz", max_requests=6, window_seconds=60)
    lesson = db.get(Lesson, lesson_id)
    if lesson:
        topic = lesson.topic
        summary = lesson.summary
        seg_dicts = _segment_dicts(lesson)
        source_notes = lesson.source_notes_text or ""
        is_demo = lesson.is_demo
    elif fallback:
        topic = fallback.get("topic") or fallback.get("title") or "Lesson"
        summary = fallback.get("summary") or ""
        seg_dicts = fallback.get("segments") or []
        source_notes = fallback.get("source_notes_text") or ""
        is_demo = bool(fallback.get("is_demo", False))
    else:
        raise HTTPException(status_code=404, detail="Lesson not found.")

    result = generate_lesson_quiz(
        topic=topic,
        lesson_summary=summary,
        segments=seg_dicts,
        source_notes_text=source_notes,
        is_demo=is_demo,
    )
    if lesson:
        if lesson.quiz_set:
            lesson.quiz_set.mcqs = result["mcqs"]
            lesson.quiz_set.short_answers = result["short_answers"]
            lesson.quiz_set.is_demo = result["is_demo"]
        else:
            db.add(
                QuizSet(
                    lesson_id=lesson.id,
                    mcqs=result["mcqs"],
                    short_answers=result["short_answers"],
                    is_demo=result["is_demo"],
                )
            )
        db.commit()
        db.refresh(lesson)
        return QuizSetSchema(
            lesson_id=lesson.id,
            mcqs=lesson.quiz_set.mcqs,
            short_answers=lesson.quiz_set.short_answers,
            is_demo=lesson.quiz_set.is_demo,
            updated_at=lesson.quiz_set.updated_at,
        )

    return QuizSetSchema(
        lesson_id=lesson_id,
        mcqs=result["mcqs"],
        short_answers=result["short_answers"],
        is_demo=result["is_demo"],
        updated_at=datetime.now(timezone.utc),
    )


# ---------------------------------------------------------------------------
# Swap Video (Side-by-Side Instant Replacement)
# ---------------------------------------------------------------------------


@router.post("/lessons/{lesson_id}/segments/{segment_id}/swap", response_model=LessonDetailSchema)
def api_swap_segment_video(
    lesson_id: str,
    segment_id: str,
    req: SwapVideoRequest = SwapVideoRequest(),
    db: Session = Depends(get_db),
):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    seg = db.get(LessonSegment, segment_id)
    if not seg or seg.lesson_id != lesson_id:
        raise HTTPException(status_code=404, detail="Segment not found.")

    # Gather valid non-rejected alternative candidates (preferring same subtopic first)
    used_ids = {s.video_id for s in lesson.segments if s.id != seg.id}
    valid_cands = [
        c
        for c in lesson.candidates
        if c.status != "rejected"
        and c.embeddable
        and c.video_id != seg.video_id
    ]
    if not valid_cands:
        raise HTTPException(status_code=404, detail="No alternative verified video available to swap.")

    chosen = None
    if req.video_id:
        chosen = next((c for c in valid_cands if c.video_id == req.video_id), None)
    if not chosen:
        same_sub = [
            c for c in valid_cands
            if c.subtopic_title.lower() == seg.subtopic_title.lower() and c.video_id not in used_ids
        ]
        same_sub.sort(key=lambda x: x.score_total, reverse=True)
        if same_sub:
            chosen = same_sub[0]
    if not chosen:
        unused = [c for c in valid_cands if c.video_id not in used_ids]
        unused.sort(key=lambda x: x.score_total, reverse=True)
        chosen = unused[0] if unused else sorted(valid_cands, key=lambda x: x.score_total, reverse=True)[0]

    dur = int(chosen.duration_seconds or 0)
    end_sec = min(dur, 480) if dur > 0 else 240
    seg.video_id = chosen.video_id
    seg.video_title = chosen.title
    seg.channel_name = chosen.channel_name
    seg.video_url = chosen.url
    seg.thumbnail_url = chosen.thumbnail_url
    seg.source_type = chosen.source_type
    seg.embeddable = chosen.embeddable
    seg.start_seconds = 0
    seg.end_seconds = end_sec
    seg.duration_seconds = max(1, end_sec)
    seg.relevance_score = chosen.score_total
    seg.score_breakdown = chosen.score_breakdown or {}
    seg.selection_status = chosen.status
    seg.transcript_snippet = (chosen.description or "")[:500]

    lesson.total_duration_seconds = sum(s.duration_seconds for s in lesson.segments)
    db.commit()
    db.refresh(lesson)
    return lesson


# ---------------------------------------------------------------------------
# Timestamped Personal Bookmarks
# ---------------------------------------------------------------------------


@router.get("/lessons/{lesson_id}/bookmarks", response_model=list[BookmarkSchema])
def api_list_bookmarks(lesson_id: str, db: Session = Depends(get_db)):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    return lesson.bookmarks


@router.post("/lessons/{lesson_id}/bookmarks", response_model=BookmarkSchema)
def api_create_bookmark(lesson_id: str, req: BookmarkCreateRequest, db: Session = Depends(get_db)):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    bm = Bookmark(
        lesson_id=lesson_id,
        segment_id=req.segment_id,
        chapter_index=req.chapter_index,
        chapter_title=req.chapter_title,
        timestamp_seconds=req.timestamp_seconds,
        note=req.note.strip(),
    )
    db.add(bm)
    db.commit()
    db.refresh(bm)
    return bm


@router.delete("/lessons/{lesson_id}/bookmarks/{bookmark_id}")
def api_delete_bookmark(lesson_id: str, bookmark_id: str, db: Session = Depends(get_db)):
    bm = db.get(Bookmark, bookmark_id)
    if not bm or bm.lesson_id != lesson_id:
        raise HTTPException(status_code=404, detail="Bookmark not found.")
    db.delete(bm)
    db.commit()
    return {"deleted": True, "bookmark_id": bookmark_id}


# ---------------------------------------------------------------------------
# Spaced-Repetition Flashcards
# ---------------------------------------------------------------------------


@router.get("/lessons/{lesson_id}/flashcards", response_model=list[FlashcardSchema])
def api_list_flashcards(lesson_id: str, db: Session = Depends(get_db)):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    return lesson.flashcards


@router.post("/lessons/{lesson_id}/flashcards", response_model=FlashcardSchema)
def api_create_flashcard(lesson_id: str, req: FlashcardCreateRequest, db: Session = Depends(get_db)):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    card = Flashcard(
        lesson_id=lesson_id,
        front=req.front.strip(),
        back=req.back.strip(),
        chapter=req.chapter.strip(),
    )
    db.add(card)
    db.commit()
    db.refresh(card)
    return card


@router.post("/lessons/{lesson_id}/flashcards/generate", response_model=list[FlashcardSchema])
def api_generate_flashcards(
    lesson_id: str,
    request: Request,
    fallback: dict[str, Any] | None = None,
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request, "generate_flashcards", max_requests=6, window_seconds=60)
    lesson = db.get(Lesson, lesson_id)
    if lesson:
        topic = lesson.topic
        summary = lesson.summary
        source_notes = lesson.source_notes_text or ""
        is_demo = lesson.is_demo
        seg_dicts = _segment_dicts(lesson)
    elif fallback:
        topic = fallback.get("topic") or fallback.get("title") or "Lesson"
        summary = fallback.get("summary") or ""
        source_notes = fallback.get("source_notes_text") or ""
        is_demo = bool(fallback.get("is_demo", False))
        seg_dicts = fallback.get("segments") or []
    else:
        raise HTTPException(status_code=404, detail="Lesson not found.")

    # Call Gemini outside DB write lock
    cards_data = generate_lesson_flashcards(
        topic=topic,
        lesson_summary=summary,
        segments=seg_dicts,
        source_notes_text=source_notes,
        is_demo=is_demo,
    )

    if lesson:
        for c in cards_data:
            db.add(
                Flashcard(
                    lesson_id=lesson_id,
                    front=c["front"],
                    back=c["back"],
                    chapter=c.get("chapter", ""),
                )
            )
        db.commit()
        db.refresh(lesson)
        return lesson.flashcards

    import uuid
    now = datetime.now(timezone.utc)
    return [
        FlashcardSchema(
            id=str(uuid.uuid4()),
            lesson_id=lesson_id,
            front=c["front"],
            back=c["back"],
            chapter=c.get("chapter", ""),
            mastery_level=0,
            review_count=0,
            created_at=now,
        )
        for c in cards_data
    ]


@router.post("/lessons/{lesson_id}/flashcards/{card_id}/review", response_model=FlashcardSchema)
def api_review_flashcard(
    lesson_id: str,
    card_id: str,
    req: FlashcardReviewRequest,
    db: Session = Depends(get_db),
):
    card = db.get(Flashcard, card_id)
    if not card or card.lesson_id != lesson_id:
        raise HTTPException(status_code=404, detail="Flashcard not found.")
    card.review_count = (card.review_count or 0) + 1
    if req.got_it:
        card.mastery_level = min(2, (card.mastery_level or 0) + 1)
    else:
        card.mastery_level = 0
    db.commit()
    db.refresh(card)
    return card


@router.delete("/lessons/{lesson_id}/flashcards/{card_id}")
def api_delete_flashcard(lesson_id: str, card_id: str, db: Session = Depends(get_db)):
    card = db.get(Flashcard, card_id)
    if not card or card.lesson_id != lesson_id:
        raise HTTPException(status_code=404, detail="Flashcard not found.")
    db.delete(card)
    db.commit()
    return {"deleted": True, "card_id": card_id}


# ---------------------------------------------------------------------------
# AI Last-Minute Revision Video Storyboard (Stateless Vercel-Ready)
# ---------------------------------------------------------------------------


@router.post("/lessons/{lesson_id}/revision-video/generate")
def api_generate_revision_video(
    lesson_id: str,
    request: Request,
    fallback: dict[str, Any] | None = None,
    section: int | None = None,
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request, "generate_revision_video", max_requests=24, window_seconds=60)
    lesson = db.get(Lesson, lesson_id)
    if lesson:
        topic = lesson.topic
        summary = lesson.summary
        seg_dicts = _segment_dicts(lesson)
        source_notes = lesson.source_notes_text or ""
        is_demo = lesson.is_demo
    elif fallback:
        topic = fallback.get("topic") or fallback.get("title") or "Lesson"
        summary = fallback.get("summary") or ""
        seg_dicts = fallback.get("segments") or []
        source_notes = fallback.get("source_notes_text") or ""
        is_demo = bool(fallback.get("is_demo", False))
    else:
        raise HTTPException(status_code=404, detail="Lesson not found.")

    try:
        return generate_revision_video_storyboard(
            topic=topic, lesson_summary=summary, segments=seg_dicts,
            source_notes_text=source_notes, is_demo=is_demo, section=section,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="AI teaching is temporarily unavailable. Retry this section.") from exc


class NarrationRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2400)
    voice: Literal["Kore", "Charon", "Sulafat"] = "Kore"


@router.post("/revision-video/narrate")
def api_narrate(body: NarrationRequest, request: Request):
    from app.modules.lesson_media import narrate

    enforce_rate_limit(request, "narration", max_requests=30, window_seconds=60)
    try:
        audio = narrate(body.text, body.voice)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=(
            "Could not generate the voice. Check Gemini TTS access or quota and retry."
        )) from exc
    return Response(audio, media_type="audio/wav", headers={"Cache-Control": "no-store"})
