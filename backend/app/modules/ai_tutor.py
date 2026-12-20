"""Deep, accurate, multi-video timestamp-aware AI Teaching Assistant powered by Gemini API."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import re
from typing import Any

from app.config import get_settings
from app.modules.cache_service import cache_get, cache_set
from app.modules.gemini_client import generate_text
from app.modules.transcript_service import fetch_transcript

ORDINAL_MAP = {
    "1st": 0, "first": 0, "one": 0, "1": 0,
    "2nd": 1, "second": 1, "two": 1, "2": 1,
    "3rd": 2, "third": 2, "three": 2, "3": 2,
    "4th": 3, "fourth": 3, "four": 3, "4": 3,
    "5th": 4, "fifth": 4, "five": 4, "5": 4,
    "6th": 5, "sixth": 5, "six": 5, "6": 5,
    "7th": 6, "seventh": 6, "seven": 6, "7": 6,
    "8th": 7, "eighth": 7, "eight": 7, "8": 7,
    "9th": 8, "ninth": 8, "nine": 8, "9": 8,
    "10th": 9, "tenth": 9, "ten": 9, "10": 9,
}


def _detect_target_chapter_index(question: str, default_index: int | None, total: int) -> int | None:
    """Detect if the student explicitly asks about e.g. '3rd video', 'fourth chapter', 'video 2'."""
    low = (question or "").lower()
    patterns = [
        r"\b(1st|2nd|3rd|4th|5th|6th|7th|8th|9th|10th|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth)\s+(?:video|chapter|part|lesson|segment|clip)\b",
        r"\b(?:video|chapter|part|lesson|segment|clip)\s*(?:#|no\.?|number)?\s*(\d{1,2})\b",
    ]
    for pat in patterns:
        m = re.search(pat, low)
        if m:
            tok = m.group(1)
            if tok in ORDINAL_MAP:
                idx = ORDINAL_MAP[tok]
            elif tok.isdigit():
                idx = int(tok) - 1
            else:
                continue
            if 0 <= idx < total:
                return idx
    if default_index is not None and 0 <= default_index < total:
        return default_index
    return 0 if total > 0 else None


def _fmt_mmss(seconds: float) -> str:
    s = max(0, int(seconds))
    m, sec = divmod(s, 60)
    return f"{m:02d}:{sec:02d}"


def _get_cached_transcript_text(video_id: str, video_language: str = "en", max_chars: int = 6000) -> str:
    """Fetch & cache permitted YouTube captions WITH [MM:SS] timestamps."""
    if not video_id or video_id.startswith("DEMO-"):
        return ""
    key = f"tr_ts_v2:{video_id}"
    cached = cache_get(key)
    if cached is not None:
        return cached[:max_chars]

    langs = [video_language, f"{video_language}-IN", "en", "en-US", "en-GB"]
    tr = fetch_transcript(video_id, languages=langs)
    if not tr.get("available"):
        cache_set(key, "", ttl_seconds=3600)
        return ""

    entries = tr.get("entries") or []
    lines: list[str] = []
    total = 0
    for e in entries:
        line = f"[{_fmt_mmss(e.get('start', 0))}] {e.get('text', '').strip()}"
        if total + len(line) + 1 > 12000:
            break
        lines.append(line)
        total += len(line) + 1
    text = "\n".join(lines) if lines else (tr.get("full_text") or "")[:12000]
    cache_set(key, text, ttl_seconds=7200)
    return text[:max_chars]


def _fetch_all_transcripts_parallel(
    segments: list[dict[str, Any]],
    video_language: str,
    target_idx: int | None,
) -> dict[int, str]:
    """Fetch transcripts for ALL videos in parallel (giving focused video more chars)."""
    results: dict[int, str] = {}
    if not segments:
        return results

    def _one(idx: int, seg: dict[str, Any]) -> tuple[int, str]:
        vid = seg.get("video_id", "")
        budget = 7500 if idx == target_idx else 3200
        return idx, _get_cached_transcript_text(vid, video_language=video_language, max_chars=budget)

    # Cap parallel transcript reads to first 8 videos to stay super snappy
    indexed = list(enumerate(segments[:8]))
    with ThreadPoolExecutor(max_workers=min(6, len(indexed))) as pool:
        futs = [pool.submit(_one, idx, seg) for idx, seg in indexed]
        for fut in as_completed(futs):
            try:
                i, txt = fut.result()
                results[i] = txt
            except Exception:
                pass
    return results


def _clean_output(text: str) -> str:
    """Remove ugly raw LaTeX/dollar artifacts from LLM output."""
    if not text:
        return ""
    s = text.replace("$$", "").replace("\\(", "").replace("\\)", "").replace("\\[", "").replace("\\]", "")
    s = s.replace("\\rightarrow", "→").replace("\\to", "→").replace("\\Rightarrow", "⇒")
    s = s.replace("\\times", "×").replace("\\cdot", "·").replace("\\leq", "≤").replace("\\geq", "≥")
    s = s.replace("\\neq", "≠").replace("\\approx", "≈").replace("\\_", "_")
    # Strip inline $math$ delimiters (e.g. $x^2$ -> x^2) without breaking prices like $50
    s = re.sub(r"\$([^$\n]*[A-Za-z_^{}\\]+[^$\n]*)\$", r"\1", s)
    return s.strip()


def answer_student_question(
    topic: str,
    lesson_summary: str,
    segments: list[dict[str, Any]],
    question: str,
    chapter_index: int | None = None,
    quick_action: str | None = None,
    chat_history: list[dict[str, str]] | None = None,
    is_demo: bool = False,
    source_notes_text: str = "",
    video_language: str = "en",
) -> dict[str, Any]:
    """
    Answer ANY student question deeply & accurately using ALL videos' timestamped transcripts.
    Cites clickable cross-video tags like [V2 03:45] so clicking jumps straight to ANY video at that exact second!
    """
    target_idx = _detect_target_chapter_index(question, chapter_index, len(segments))
    current_chapter = segments[target_idx] if (target_idx is not None and 0 <= target_idx < len(segments)) else None

    chapter_label = (
        f"Video {target_idx + 1}: {current_chapter.get('video_title') or current_chapter.get('chapter_title', '')}"
        if current_chapter
        else "Full Lesson"
    )

    settings = get_settings()
    if settings.has_gemini and not is_demo:
        # Fetch timestamped transcripts for ALL lesson videos in parallel!
        all_transcripts = _fetch_all_transcripts_parallel(segments, video_language, target_idx)

        videos_block_parts: list[str] = []
        for i, s in enumerate(segments):
            vnum = i + 1
            tr = all_transcripts.get(i, "")
            header = (
                f"=== VIDEO {vnum}: \"{s.get('video_title') or s.get('chapter_title','')}\" "
                f"(Channel: {s.get('channel_name','Unknown')}, Level: {s.get('difficulty','')}) ==="
            )
            if tr:
                videos_block_parts.append(f"{header}\n{tr}")
            else:
                desc = (s.get("transcript_snippet") or s.get("summary") or "")[:450]
                videos_block_parts.append(
                    f"{header}\n[No captions available from YouTube for Video {vnum}. Description: {desc}]"
                )
        all_videos_context = "\n\n".join(videos_block_parts)

        history_text = ""
        if chat_history:
            recent = chat_history[-6:]
            history_text = "\n".join(f"{m['role'].upper()}: {m['content'][:450]}" for m in recent)

        uploaded_block = ""
        if source_notes_text and source_notes_text.strip():
            uploaded_block = (
                f"\nSTUDENT'S UPLOADED NOTES EXCERPT:\n\"\"\"\n{source_notes_text[:5000]}\n\"\"\"\n"
            )

        system = (
            "You are EDUFLIX AI, a deeply accurate, crystal-clear personal professor. "
            "Write strictly in clean, natural ENGLISH. "
            "FORMATTING RULES (STRICT):\n"
            "- NEVER use LaTeX or dollar-sign math syntax ($ or $$ or \\rightarrow or \\frac). "
            "Write formulas in clean plain Unicode text like: 6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂ or O(n log n) or x².\n"
            "- Use clean short headings, bullet points, numbered steps, and **bold** only for key terms.\n"
            "- Whenever a concept appears in ANY video's transcript (Video 1, Video 2, Video 3, Video 4, etc.), "
            "cite it with the EXACT clickable tag format: [V<number> <MM:SS>] — for example: [V1 02:14], [V3 04:05].\n"
            "- You can cite timestamps from ANY video in the list, not just the currently open video!\n"
            "- NEVER invent or guess timestamps. If a video has no captions available, state clearly that captions were unavailable for that video and still explain the concept accurately."
        )
        prompt = f"""
Lesson Topic: {topic}
Currently Active Video in Player: Video {(target_idx + 1) if target_idx is not None else 1}

ALL VIDEOS & TIMESTAMPED TRANSCRIPTS IN THIS LESSON:
{all_videos_context}
{uploaded_block}

Recent Conversation:
{history_text}

Quick Action Hint: {quick_action or 'None'}
Student Question: {question}

Give a thorough, accurate, easy-to-understand answer with exact [V# MM:SS] links to the right video(s) whenever supported by the transcripts.
"""
        raw_reply = generate_text(prompt, system_instruction=system, temperature=0.25)
        return {"content": _clean_output(raw_reply), "chapter_context": chapter_label, "is_demo": False}

    # Demo fallback with clickable cross-video timestamp tag
    ch = current_chapter or (segments[0] if segments else {})
    vnum = (target_idx or 0) + 1
    title = ch.get("chapter_title", topic)
    summary = ch.get("summary", lesson_summary)
    kps = ch.get("key_points", [])
    bullets = "\n".join(f"- {p}" for p in kps) if kps else f"- Core concept: {title}"
    body = f"**{title}** [V{vnum} 00:30]\n\n{summary}\n\n**Key takeaways:**\n{bullets}"
    prefix = "Demo Mode Tutor — Add GEMINI_API_KEY in backend/.env for live AI answers.\n\n"
    return {"content": prefix + body, "chapter_context": chapter_label, "is_demo": True}
