"""Instant (<2ms) metadata-based weighted scorer for Turbo lesson generation."""

import math
import re
from typing import Any

from app.config import get_settings
from app.modules.language_utils import get_language_name, matches_target_language, normalize_lang_code

STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "what", "how", "why",
    "are", "was", "were", "have", "has", "had", "not", "but", "about", "explained",
    "in", "of", "to", "a", "an", "on", "is", "by", "as", "at", "or", "be", "it",
    "video", "tutorial", "english", "hindi", "tamil", "kannada", "telugu", "malayalam",
}

EDUCATIONAL_POSITIVE = {
    "explained", "lecture", "tutorial", "lesson", "class", "chapter", "course",
    "concept", "basics", "introduction", "complete", "animation", "3d", "notes",
    "derivation", "exam", "cbse", "ncert", "neet", "jee", "science", "biology",
    "physics", "chemistry", "math", "engineering", "full", "one shot", "crash",
}

NON_EDUCATIONAL_NEGATIVE = {
    "prank", "vlog", "funny", "meme", "remix", "song", "songs", "music", "trailer", "teaser",
    "reaction", "roast", "tiktok", "shorts", "compilation", "unboxing", "gameplay",
    "highlights", "gossip", "celebrity", "movie", "cricket", "football",
    "cover", "violin", "guitar", "piano", "flute", "drums", "melody", "jukebox",
    "lyrical", "lyrics", "karaoke", "bgm", "soundtrack", "concert", "dj", "mashup",
    "acoustic", "unplugged", "singer", "album", "rock", "pop", "rap", "hiphop", "bhajan",
    "qawwali", "mantra", "devotional", "dance", "choreography", "ringtone", "whatsapp status",
}

# YouTube categoryIds that are strictly entertainment/music/non-educational
BLOCKED_YOUTUBE_CATEGORIES = {
    "1",   # Film & Animation
    "2",   # Autos & Vehicles
    "10",  # Music
    "15",  # Pets & Animals
    "17",  # Sports
    "19",  # Travel & Events
    "20",  # Gaming
    "23",  # Comedy
    "24",  # Entertainment
    "29",  # Nonprofits & Activism
}

# Generic adjectives that frequently collide with music/movies (e.g. "classical" -> "classical rock")
GENERIC_COLLISION_WORDS = {
    "classical", "modern", "basic", "advanced", "natural", "simple", "direct", "global",
    "local", "general", "special", "static", "dynamic", "normal", "standard", "linear",
    "independent", "dependent", "free", "open", "power", "energy", "wave", "flow", "space",
}

ACCURACY_DISCLAIMER = (
    "Turbo ranking evaluates available YouTube metadata, strict language signals, and "
    "educational keywords — not an independent verification of factual accuracy."
)


def _tokenize(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {t for t in tokens if len(t) > 1 and t not in STOP_WORDS}


def instant_rank_candidates(
    topic: str,
    subtopic_title: str,
    subtopic_concepts: list[str],
    candidates: list[dict[str, Any]],
    already_selected_ids: set[str] | None = None,
    target_language: str = "en",
) -> list[dict[str, Any]]:
    """
    Ultra-fast deterministic weighted scoring (no blocking LLM or transcript calls).
    Weights: Semantic 35%, Coverage 25%, Quality 20%, Credibility 10%, Uniqueness 10%.
    """
    weights = get_settings().scoring_weights
    already_selected_ids = already_selected_ids or set()
    lang_code = normalize_lang_code(target_language)
    lang_name = get_language_name(lang_code)

    target_tokens = _tokenize(f"{topic} {subtopic_title}")
    concept_tokens = _tokenize(" ".join(subtopic_concepts or []))
    all_target = target_tokens | concept_tokens

    ranked: list[dict[str, Any]] = []
    for c in candidates:
        vid = c["video_id"]
        title = c.get("title", "")
        desc = (c.get("description") or "")[:600]
        combined_low = f"{title} {desc}".lower()
        title_tokens = _tokenize(title)
        desc_tokens = _tokenize(desc)

        if not c.get("embeddable", True):
            breakdown = {k: 0 for k in weights}
            ranked.append(
                {
                    **c,
                    "subtopic_title": subtopic_title,
                    "status": "rejected",
                    "rejection_reason": "Embedding disabled by video owner/platform.",
                    "score_total": 0.0,
                    "score_breakdown": breakdown,
                    "evaluation_notes": "Skipped non-embeddable video.",
                    "accuracy_disclaimer": ACCURACY_DISCLAIMER,
                }
            )
            continue

        # Strict language check
        lang_ok, lang_reason = matches_target_language(c, lang_code)
        if not lang_ok and "Could not verify" not in lang_reason:
            breakdown = {k: 0 for k in weights}
            ranked.append(
                {
                    **c,
                    "subtopic_title": subtopic_title,
                    "status": "rejected",
                    "rejection_reason": f"Language mismatch: {lang_reason}",
                    "score_total": 0.0,
                    "score_breakdown": breakdown,
                    "evaluation_notes": f"Filtered out to keep videos strictly in {lang_name}.",
                    "accuracy_disclaimer": ACCURACY_DISCLAIMER,
                }
            )
            continue

        # Hard block Music, Film, Comedy, Gaming, Entertainment, Sports categories
        cat_id = str(c.get("category_id") or "")
        if cat_id in BLOCKED_YOUTUBE_CATEGORIES:
            breakdown = {k: 0 for k in weights}
            ranked.append(
                {
                    **c,
                    "subtopic_title": subtopic_title,
                    "status": "rejected",
                    "rejection_reason": f"Non-educational YouTube category (categoryId={cat_id}).",
                    "score_total": 0.0,
                    "score_breakdown": breakdown,
                    "evaluation_notes": "Blocked non-educational category (music/entertainment/gaming/film).",
                    "accuracy_disclaimer": ACCURACY_DISCLAIMER,
                }
            )
            continue

        # Strong non-educational / music keyword filter (UNCONDITIONAL — never bypassed by 1 word like "classical")
        neg_hits = [w for w in NON_EDUCATIONAL_NEGATIVE if re.search(rf"\b{re.escape(w)}\b", combined_low)]
        if neg_hits:
            breakdown = {k: 5 for k in weights}
            ranked.append(
                {
                    **c,
                    "subtopic_title": subtopic_title,
                    "status": "rejected",
                    "rejection_reason": f"Music/entertainment keywords detected ({', '.join(neg_hits[:3])}).",
                    "score_total": 5.0,
                    "score_breakdown": breakdown,
                    "evaluation_notes": "Blocked by strict educational quality guard.",
                    "accuracy_disclaimer": ACCURACY_DISCLAIMER,
                }
            )
            continue

        # Require real subject-specific overlap (avoid false matches on generic words like "classical")
        core_target = {w for w in target_tokens if w not in GENERIC_COLLISION_WORDS} or target_tokens
        specific_matches = (title_tokens | desc_tokens) & core_target
        if len(core_target) >= 2 and len(specific_matches) == 0:
            breakdown = {k: 10 for k in weights}
            ranked.append(
                {
                    **c,
                    "subtopic_title": subtopic_title,
                    "status": "rejected",
                    "rejection_reason": "No specific concept overlap with the requested topic.",
                    "score_total": 10.0,
                    "score_breakdown": breakdown,
                    "evaluation_notes": "Rejected to prevent unrelated videos from entering your lesson.",
                    "accuracy_disclaimer": ACCURACY_DISCLAIMER,
                }
            )
            continue

        # 1. Semantic relevance (title overlap weighed heavily)
        if target_tokens:
            title_overlap = len(title_tokens & target_tokens) / len(target_tokens)
            body_overlap = len((title_tokens | desc_tokens) & target_tokens) / len(target_tokens)
            semantic = min(100.0, 20.0 + title_overlap * 60.0 + body_overlap * 25.0)
        else:
            semantic = 55.0

        # 2. Educational coverage (concept term matches)
        if all_target:
            cov_ratio = len((title_tokens | desc_tokens) & all_target) / len(all_target)
            coverage = min(100.0, 25.0 + cov_ratio * 75.0)
        else:
            coverage = 55.0

        # 3. Explanation quality (positive educational markers + ideal duration 3–18 min)
        pos_hits = sum(1 for kw in EDUCATIONAL_POSITIVE if kw in combined_low)
        dur = int(c.get("duration_seconds") or 0)
        dur_bonus = 20.0 if 180 <= dur <= 1200 else (10.0 if 60 <= dur <= 1800 else 0.0)
        quality = min(100.0, 45.0 + pos_hits * 7.0 + dur_bonus - len(neg_hits) * 15.0)

        # 4. Source credibility (log views + likes ratio)
        views = int(c.get("view_count") or 0)
        likes = int(c.get("like_count") or 0)
        view_score = min(65.0, math.log10(max(1, views)) * 11.0)
        like_bonus = min(35.0, (likes / views) * 800.0) if views > 100 and likes > 0 else 10.0
        credibility = min(100.0, max(20.0, view_score + like_bonus))

        # 5. Content uniqueness
        uniqueness = 25.0 if vid in already_selected_ids else 95.0

        breakdown = {
            "semantic_relevance": round(semantic, 1),
            "educational_coverage": round(coverage, 1),
            "explanation_quality": round(quality, 1),
            "source_credibility": round(credibility, 1),
            "content_uniqueness": round(uniqueness, 1),
        }
        total = round(
            breakdown["semantic_relevance"] * weights["semantic_relevance"]
            + breakdown["educational_coverage"] * weights["educational_coverage"]
            + breakdown["explanation_quality"] * weights["explanation_quality"]
            + breakdown["source_credibility"] * weights["source_credibility"]
            + breakdown["content_uniqueness"] * weights["content_uniqueness"],
            1,
        )

        # Bonus penalty if language metadata wasn't explicitly confirmed
        if not lang_ok:
            status = "needs_review"
            note = f"Turbo match ({lang_name} could not be strictly confirmed from metadata; marked for review)."
        elif total >= 55.0:
            status = "selected"
            note = f"Fast metadata match for '{subtopic_title}' in {lang_name}."
        else:
            status = "needs_review"
            note = f"Moderate metadata match ({total}/100) for '{subtopic_title}'."

        ranked.append(
            {
                **c,
                "subtopic_title": subtopic_title,
                "status": status,
                "rejection_reason": "",
                "score_total": total,
                "score_breakdown": breakdown,
                "evaluation_notes": note,
                "accuracy_disclaimer": ACCURACY_DISCLAIMER,
            }
        )

    ranked.sort(
        key=lambda x: (x["status"] == "selected", x["status"] == "needs_review", x["score_total"]),
        reverse=True,
    )
    return ranked
