"""Weighted relevance scoring & strict language/quality filtering engine."""

from typing import Any

from app.config import get_settings
from app.modules.gemini_client import generate_json
from app.modules.language_utils import (
    get_language_name,
    matches_target_language,
    normalize_lang_code,
)

ACCURACY_DISCLAIMER = (
    "Score reflects AI evaluation of available metadata/transcript alignment only — "
    "not an independent verification of factual accuracy."
)


def compute_weighted_score(breakdown: dict[str, float], weights: dict[str, float] | None = None) -> float:
    w = weights or get_settings().scoring_weights
    total = (
        float(breakdown.get("semantic_relevance", 0)) * w["semantic_relevance"]
        + float(breakdown.get("educational_coverage", 0)) * w["educational_coverage"]
        + float(breakdown.get("explanation_quality", 0)) * w["explanation_quality"]
        + float(breakdown.get("source_credibility", 0)) * w["source_credibility"]
        + float(breakdown.get("content_uniqueness", 0)) * w["content_uniqueness"]
    )
    return round(max(0.0, min(100.0, total)), 1)


def analyse_candidates(
    topic: str,
    subtopic_title: str,
    subtopic_concepts: list[str],
    candidates: list[dict[str, Any]],
    already_selected_ids: set[str] | None = None,
    target_language: str = "en",
) -> list[dict[str, Any]]:
    """
    Evaluate candidate videos strictly by:
      1. Language match (MUST be spoken in target_language ONLY)
      2. Embeddability
      3. Weighted AI rubric (35% semantic, 25% coverage, 20% quality, 10% credibility, 10% uniqueness)
    ALL output notes/reasons are strictly in ENGLISH.
    """
    settings = get_settings()
    weights = settings.scoring_weights
    already_selected_ids = already_selected_ids or set()
    lang_code = normalize_lang_code(target_language)
    lang_name = get_language_name(lang_code)

    if not candidates:
        return []

    # Pre-check hard rejects (non-embeddable or explicit wrong language) so we don't waste Gemini tokens
    pre_results: dict[str, dict[str, Any]] = {}
    to_evaluate: list[dict[str, Any]] = []

    for c in candidates:
        vid = c["video_id"]
        if not c.get("embeddable", True):
            pre_results[vid] = {
                "status": "rejected",
                "rejection_reason": "Embedding disabled by video owner/platform.",
                "evaluation_notes": "Cannot be embedded in EDUFLIX AI player.",
                "score_breakdown": {
                    "semantic_relevance": 0,
                    "educational_coverage": 0,
                    "explanation_quality": 0,
                    "source_credibility": 0,
                    "content_uniqueness": 0,
                },
            }
            continue

        lang_ok, lang_reason = matches_target_language(c, lang_code)
        if not lang_ok and "Could not verify" not in lang_reason:
            pre_results[vid] = {
                "status": "rejected",
                "rejection_reason": f"Language mismatch: {lang_reason}",
                "evaluation_notes": f"Rejected to avoid mixed languages. Selected language is {lang_name}.",
                "score_breakdown": {
                    "semantic_relevance": 0,
                    "educational_coverage": 0,
                    "explanation_quality": 0,
                    "source_credibility": 0,
                    "content_uniqueness": 0,
                },
            }
            continue

        to_evaluate.append(c)

    eval_map: dict[str, dict[str, Any]] = {}
    if to_evaluate and settings.has_gemini:
        compact_candidates = []
        for c in to_evaluate:
            compact_candidates.append(
                {
                    "video_id": c["video_id"],
                    "title": c["title"],
                    "channel_name": c.get("channel_name", ""),
                    "duration_seconds": c.get("duration_seconds", 0),
                    "audio_language": c.get("audio_language") or c.get("language", ""),
                    "description": (c.get("description") or "")[:380],
                    "has_transcript": bool(c.get("has_transcript")),
                    "transcript_excerpt": (c.get("transcript_excerpt") or "")[:550],
                    "already_selected_elsewhere": c["video_id"] in already_selected_ids,
                }
            )

        prompt = f"""
You are a strict educational content evaluator.
Main Lesson Topic: "{topic}"
Target Subtopic: "{subtopic_title}"
Key Concepts Expected: {subtopic_concepts}
REQUIRED Video Spoken Language: {lang_name} ({lang_code})

STRICT RULES:
1. Write ALL evaluation_notes and rejection_reason text in ENGLISH ONLY.
2. REJECT any video that is NOT actually spoken/taught in {lang_name} (even if its title is written in English).
3. REJECT any video that is unrelated, off-topic, clickbait, entertainment, vlog, music, news, or does not clearly TEACH "{subtopic_title}" within the context of "{topic}".
4. If the video clearly teaches the concept in {lang_name} and has strong metadata/transcript evidence, set status="selected".
5. If a transcript is unavailable and relevance or spoken language cannot be fully confirmed, set status="needs_review" (never falsely claim verified).

Score each criterion from 0 to 100:
- semantic_relevance (weight {weights['semantic_relevance']:.0%})
- educational_coverage (weight {weights['educational_coverage']:.0%})
- explanation_quality (weight {weights['explanation_quality']:.0%})
- source_credibility (weight {weights['source_credibility']:.0%})
- content_uniqueness (weight {weights['content_uniqueness']:.0%})

Candidates:
{compact_candidates}

Return ONLY a JSON array with one object per candidate:
[
  {{
    "video_id": "...",
    "status": "selected | needs_review | rejected",
    "rejection_reason": "Empty if selected, else concise English reason",
    "evaluation_notes": "1-2 sentence transparent English justification",
    "score_breakdown": {{
      "semantic_relevance": 0,
      "educational_coverage": 0,
      "explanation_quality": 0,
      "source_credibility": 0,
      "content_uniqueness": 0
    }}
  }}
]
"""
        try:
            evaluations = generate_json(prompt, temperature=0.1)
            eval_map = {
                e["video_id"]: e
                for e in evaluations
                if isinstance(e, dict) and e.get("video_id")
            }
        except Exception:
            eval_map = {}

    enriched: list[dict[str, Any]] = []
    for c in candidates:
        vid = c["video_id"]
        if vid in pre_results:
            ev = pre_results[vid]
        else:
            ev = eval_map.get(vid)

        if ev:
            breakdown = ev.get("score_breakdown", {})
            status = ev.get("status", "needs_review")
            reason = ev.get("rejection_reason", "")
            notes = ev.get("evaluation_notes", "")
            if not c.get("has_transcript") and status == "selected":
                status = "needs_review"
                notes = f"{notes} (Marked for review: transcript unavailable.)".strip()
        else:
            breakdown = {
                "semantic_relevance": 0,
                "educational_coverage": 0,
                "explanation_quality": 0,
                "source_credibility": 0,
                "content_uniqueness": 0,
            }
            status = "needs_review"
            reason = ""
            notes = "AI evaluation unavailable; manual review required."

        total = compute_weighted_score(breakdown, weights)
        # Enforce strict minimum score for 'selected'
        if status == "selected" and total < 55.0:
            status = "needs_review"
            notes = f"{notes} (Score {total} below auto-select threshold of 55.)".strip()

        enriched.append(
            {
                **c,
                "subtopic_title": subtopic_title,
                "status": status,
                "rejection_reason": reason,
                "score_total": total,
                "score_breakdown": breakdown,
                "evaluation_notes": notes,
                "accuracy_disclaimer": ACCURACY_DISCLAIMER,
            }
        )

    enriched.sort(key=lambda x: (x["status"] == "selected", x["status"] == "needs_review", x["score_total"]), reverse=True)
    return enriched
