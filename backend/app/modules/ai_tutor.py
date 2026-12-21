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


_QUERY_STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "what", "how", "why", "who",
    "where", "when", "did", "does", "get", "got", "pdf", "document", "notes", "file",
    "show", "tell", "give", "find", "much", "many", "about", "explain", "please",
    "video", "chapter", "his", "her", "their", "its", "was", "were", "are", "have",
    "has", "had", "can", "could", "will", "would", "all", "entire", "in", "of", "to", "is",
}


def _retrieve_relevant_note_excerpts(source_notes_text: str, question: str, max_chars: int = 12000) -> str:
    """
    Search EVERY SINGLE LINE of the entire uploaded PDF/document using IDF-weighted (rarity-based)
    scoring — so rare names/USNs/terms like 'THUSHARA M' or '1MJ24CS187' ALWAYS rank #1 above
    repeated words like 'SGPA', 'marks', or page footers, even across 100+ pages!
    """
    import math

    if not source_notes_text or not source_notes_text.strip():
        return ""

    text = source_notes_text.strip()
    if len(text) <= max_chars:
        return text

    raw_tokens = re.findall(r"[a-zA-Z0-9]+", (question or "").lower())
    keywords = list(dict.fromkeys(t for t in raw_tokens if len(t) >= 3 and t not in _QUERY_STOP_WORDS))
    if not keywords:
        return text[:max_chars]

    lines = text.splitlines()
    n_lines = max(1, len(lines))
    header_snippet = "\n".join(lines[:20])[:1600]

    # Compute document frequency (DF) & inverse document frequency (IDF) for every keyword
    line_lows = [ln.lower() for ln in lines]
    idf_weights: dict[str, float] = {}
    for kw in keywords:
        df = sum(1 for low in line_lows if kw in low)
        # Rare words (appearing on 1-2 lines) get HUGE weight; common boilerplate words get low weight
        idf_weights[kw] = math.log((n_lines + 1.0) / (df + 1.0)) + 0.5

    # Score every line using IDF-weighted hits (exact word boundary bonus + multi-keyword bonus)
    scored_indices: list[tuple[float, int]] = []
    for idx, low in enumerate(line_lows):
        score = 0.0
        matched_kws = 0
        for kw in keywords:
            w = idf_weights[kw]
            if re.search(rf"\b{re.escape(kw)}\b", low):
                score += w * 2.0
                matched_kws += 1
            elif len(kw) >= 4 and kw in low:
                score += w * 1.1
                matched_kws += 1
        if matched_kws >= 2:
            score *= 1.5
        if score > 0:
            scored_indices.append((score, idx))

    scored_indices.sort(key=lambda x: (-x[0], x[1]))

    # Keep surrounding lines around top matches (captures full table row + neighboring page context)
    picked_ranges: list[tuple[int, int]] = []
    total_chars = len(header_snippet)
    snippets: list[str] = [f"[Document Header]\n{header_snippet}"]

    for score, idx in scored_indices:
        start = max(0, idx - 3)
        end = min(len(lines), idx + 6)
        if any(not (end < ps or start > pe) for ps, pe in picked_ranges):
            continue
        block = "\n".join(lines[start:end]).strip()
        if not block:
            continue
        if total_chars + len(block) + 20 > max_chars:
            if len(snippets) > 1:
                break
            block = block[: max(500, max_chars - total_chars - 20)]
        picked_ranges.append((start, end))
        snippets.append(f"[Matched Section around line {idx + 1}]\n{block}")
        total_chars += len(block) + 20
        if len(snippets) >= 14:
            break

    if len(snippets) == 1:
        return text[:max_chars]

    return "\n\n---\n\n".join(snippets)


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
            relevant_notes = _retrieve_relevant_note_excerpts(source_notes_text, question, max_chars=9500)
            uploaded_block = (
                f"\nUPLOADED DOCUMENT / PDF CONTENT (SEARCHED ACROSS ENTIRE FILE — USE THIS AS PRIMARY FACTUAL SOURCE):\n"
                f"\"\"\"\n{relevant_notes}\n\"\"\"\n"
            )

        system = (
            "You are EDUFLIX AI, a sharp, deeply accurate personal professor and document analyst. "
            "Write strictly in clean, natural ENGLISH. "
            "FORMATTING RULES (STRICT):\n"
            "- NEVER use LaTeX or dollar-sign math syntax ($ or $$ or \\rightarrow or \\frac). "
            "Write formulas in clean plain Unicode text like: 6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂ or O(n log n) or x².\n"
            "- Use clean short headings, bullet points, numbered steps, and **bold** only for key terms.\n"
            "- If UPLOADED DOCUMENT / PDF CONTENT is provided above, answer directly and accurately from it! "
            "Extract exact names, USNs, grades, SGPA, marks, numbers, definitions, or facts immediately — "
            "NEVER tell the student to open the PDF and press Ctrl+F when the matched text is right there!\n"
            "- Whenever a concept appears in ANY video's transcript (Video 1, Video 2, Video 3, Video 4, etc.), "
            "cite it with the EXACT clickable tag format: [V<number> <MM:SS>] — for example: [V1 02:14], [V3 04:05].\n"
            "- NEVER invent or guess timestamps or numbers."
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
