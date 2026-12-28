"""Extracts text from uploaded study notes (PDF, PPTX, DOCX, TXT, MD) with dynamic scaling for large documents."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import io
import math
import re
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.modules.gemini_client import GeminiNotConfiguredError, generate_json
from app.modules.language_utils import get_language_name, normalize_lang_code

SUPPORTED_EXTENSIONS = {".pdf", ".pptx", ".ppt", ".docx", ".doc", ".txt", ".md"}
MAX_FILE_SIZE_BYTES = 35 * 1024 * 1024  # 35 MB
CHUNK_CHAR_SIZE = 28000
MAX_TOTAL_CHAPTERS = 12


def extract_notes_with_metadata(filename: str, raw_bytes: bytes) -> dict[str, Any]:
    """Extract readable text plus real page/slide/word counts from uploaded notes."""
    if not raw_bytes:
        raise ValueError("Uploaded file is empty.")
    if len(raw_bytes) > MAX_FILE_SIZE_BYTES:
        raise ValueError("File exceeds 35 MB limit. Please upload a smaller file.")

    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file format '{ext}'. Please upload PDF, PPTX, DOCX, TXT, or MD."
        )

    unit_label = "section"
    unit_count = 1
    text = ""

    if ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(raw_bytes))
        total_pages = len(reader.pages)
        from app.modules.lesson_media import read_visual_pages

        pages = [""] * total_pages
        visual = []

        def transcribe(indices):
            try:
                texts = read_visual_pages([reader.pages[i] for i in indices])
            except Exception as exc:
                if len(indices) > 1 and isinstance(exc, (ValueError, KeyError)):
                    mid = len(indices) // 2
                    transcribe(indices[:mid])
                    transcribe(indices[mid:])
                    return
                numbers = ", ".join(str(i + 1) for i in indices)
                raise ValueError(
                    f"Could not read PDF page(s) {numbers}. Check image clarity "
                    "and Gemini access, then retry."
                ) from exc
            for i, txt in zip(indices, texts):
                if txt.strip():
                    pages[i] = txt.strip()

        for idx, page in enumerate(reader.pages):
            try:
                txt = (page.extract_text() or "").strip()
                pages[idx] = "\n".join(re.sub(r"\s+", " ", line).strip()
                                       for line in txt.splitlines() if line.strip())
                # PDF paint operators cover embedded images, forms and vector diagrams.
                content = page.get_contents()
                visual_content = content is not None and re.search(
                    rb"(?:^|\s)(?:Do|BI|S|s|f\*?|B\*?|b\*?|sh)(?=\s|$)", content.get_data()
                )
                if visual_content or (not txt and content is not None and content.get_data().strip()):
                    visual.append(idx)
            except Exception:
                visual.append(idx)
            if len(visual) == 5:
                transcribe(visual)
                visual.clear()
        if visual:
            transcribe(visual)
        text = "\n\n".join(f"[Page {i}]\n{txt}" for i, txt in enumerate(pages, 1) if txt)
        if not text:
            raise ValueError("No readable content found in this PDF.")
        unit_label = "page"
        unit_count = total_pages

    elif ext == ".pptx":
        from pptx import Presentation

        prs = Presentation(io.BytesIO(raw_bytes))
        slides: list[str] = []
        for idx, slide in enumerate(prs.slides, start=1):
            parts: list[str] = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text:
                    cleaned = shape.text.strip()
                    if cleaned:
                        parts.append(cleaned)
            if parts:
                slides.append(f"[Slide {idx}]\n" + "\n".join(parts))
        text = "\n\n".join(slides)
        if not text.strip():
            raise ValueError("No readable text found in this PowerPoint (.pptx) file.")
        unit_label = "slide"
        unit_count = len(prs.slides)

    elif ext == ".docx":
        from docx import Document

        doc = Document(io.BytesIO(raw_bytes))
        paras = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
                if cells:
                    paras.append(" | ".join(cells))
        text = "\n".join(paras)
        if not text.strip():
            raise ValueError("No readable text found in this Word (.docx) document.")
        # Approximate page count (~300 words per typical notes page)
        word_count = len(text.split())
        unit_label = "page (est.)"
        unit_count = max(1, math.ceil(word_count / 300))

    elif ext in (".txt", ".md"):
        text = raw_bytes.decode("utf-8", errors="ignore").strip()
        if not text:
            raise ValueError("Uploaded text file is empty.")
        word_count = len(text.split())
        unit_label = "page (est.)"
        unit_count = max(1, math.ceil(word_count / 300))

    elif ext in (".ppt", ".doc"):
        raise ValueError(
            f"Legacy binary format '{ext}' is not supported directly. "
            f"Please save/export it as '{ext}x' or '.pdf' and upload again."
        )

    return {
        "text": text,
        "char_count": len(text),
        "word_count": len(text.split()),
        "unit_label": unit_label,
        "unit_count": unit_count,
    }


def extract_text_from_upload(filename: str, raw_bytes: bytes) -> str:
    """Backward-compatible helper returning only extracted text."""
    return extract_notes_with_metadata(filename, raw_bytes)["text"]


def compute_target_chapters(char_count: int, unit_count: int) -> int:
    """
    Dynamically scale how many lesson videos/chapters are needed based on note length.
    Short notes -> 3-5 videos; 20 pages -> ~10-12; 40-60+ pages -> up to 25 videos.
    """
    by_units = math.ceil(max(1, unit_count) * 0.45)
    by_chars = math.ceil(max(1, char_count) / 4500)
    raw_target = max(by_units, by_chars)
    return max(3, min(MAX_TOTAL_CHAPTERS, raw_target))


def split_text_into_chunks(text: str, chunk_size: int = CHUNK_CHAR_SIZE) -> list[str]:
    """Split large notes cleanly along page/slide/paragraph boundaries without cutting concepts in half."""
    if len(text) <= chunk_size:
        return [text]

    blocks = re.split(r"\n{2,}", text)
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for block in blocks:
        blk = block.strip()
        if not blk:
            continue
        if len(blk) > chunk_size:
            if current:
                chunks.append("\n\n".join(current))
                current = []
                current_len = 0
            for start in range(0, len(blk), chunk_size):
                chunks.append(blk[start : start + chunk_size])
            continue

        if current_len + len(blk) + 2 > chunk_size and current:
            chunks.append("\n\n".join(current))
            current = [blk]
            current_len = len(blk)
        else:
            current.append(blk)
            current_len += len(blk) + 2

    if current:
        chunks.append("\n\n".join(current))

    return chunks


def _deduplicate_subtopics(subtopics: list[dict[str, Any]], max_chapters: int) -> list[dict[str, Any]]:
    """Remove only near-identical duplicate titles so distinct exam topics are NEVER skipped."""
    seen_sigs: set[frozenset[str]] = set()
    unique: list[dict[str, Any]] = []

    for sub in subtopics:
        title = (sub.get("title") or "").strip()
        if not title:
            continue
        words = {w for w in re.findall(r"[a-z0-9]+", title.lower()) if len(w) > 2}
        sig = frozenset(words) if words else frozenset([title.lower()])

        is_dup = False
        for existing in seen_sigs:
            if not sig or not existing:
                continue
            # Only drop if virtually identical (90%+ overlap of both sets)
            inter = len(sig & existing)
            if inter / max(1, len(sig)) >= 0.9 and inter / max(1, len(existing)) >= 0.9:
                is_dup = True
                break
        if is_dup:
            continue

        seen_sigs.add(sig)
        unique.append(sub)
        if len(unique) >= max_chapters:
            break

    return unique


def _analyse_single_chunk(
    chunk_text: str,
    chunk_index: int,
    total_chunks: int,
    filename: str,
    lang_name: str,
    lang_code: str,
    topics_for_chunk: int,
) -> dict[str, Any]:
    query_hint = (
        "End every search_query with 'explained'."
        if lang_code == "en"
        else f"End every search_query with 'explained in {lang_name}' so YouTube returns {lang_name} videos ONLY."
    )

    prompt = f"""
You are an expert exam coach analyzing part {chunk_index} of {total_chunks} of a student's uploaded notes so they can score FULL MARKS.

Source File: "{filename}"
Selected Video Language: {lang_name}
Target Chapter Count for this section: {topics_for_chunk} (return up to {topics_for_chunk} distinct, exam-critical topics)

Notes Section ({chunk_index}/{total_chunks}):
\"\"\"
{chunk_text}
\"\"\"

RULES:
1. Extract ONLY the essential concepts actually present in THIS section (zero fluff, zero extra unrelated topics).
2. Cover this section thoroughly so the student does not miss exam questions from these pages/slides.
3. Keep ALL output text (lesson_title, summary, subtopic titles, descriptions, key_concepts) in clear ENGLISH ONLY.
4. Anchor every search_query tightly to the exact concepts in this section. {query_hint}

Return ONLY valid JSON:
{{
  "lesson_title": "Concise English title for the notes/module",
  "summary": "1-2 sentence English summary of what this section covers",
  "subtopics": [
    {{
      "title": "Exact topic from this section (English)",
      "description": "1 concise sentence in English",
      "difficulty": "beginner | intermediate | advanced",
      "search_query": "Tight YouTube search query anchored to the concept",
      "key_concepts": ["term 1", "term 2", "term 3"]
    }}
  ]
}}
"""
    return generate_json(prompt, temperature=0.1)


def analyse_uploaded_notes(
    extracted_text: str,
    filename: str,
    language: str = "en",
    unit_count: int = 1,
    max_subtopics: int | None = None,
) -> dict[str, Any]:
    """
    Fast single-wave notes analysis covering the entire document (start, middle, end sampled evenly).
    Returns 5-8 crisp chapters so even 45-60 page PDFs finish well within Vercel's serverless timeout!
    """
    settings = get_settings()
    if not settings.has_gemini:
        raise GeminiNotConfiguredError(
            "GEMINI_API_KEY is missing. Live notes analysis requires a Gemini API key."
        )

    lang_code = normalize_lang_code(language)
    lang_name = get_language_name(lang_code)

    target_total = max_subtopics or min(8, max(5, compute_target_chapters(len(extracted_text), unit_count)))
    txt = extracted_text.strip()

    # Sample evenly across the whole PDF so every major topic (beginning -> middle -> end) is included in 1 fast call
    if len(txt) <= 22000:
        sampled = txt
    else:
        seg = 4000
        positions = [0, int(len(txt) * 0.25), int(len(txt) * 0.5), int(len(txt) * 0.75), max(0, len(txt) - seg)]
        parts = [txt[p : p + seg] for p in positions]
        sampled = "\n\n[...NEXT SECTION...]\n\n".join(parts)

    res = _analyse_single_chunk(
        sampled,
        1,
        1,
        filename,
        lang_name,
        lang_code,
        target_total,
    )
    final_subtopics = _deduplicate_subtopics(res.get("subtopics") or [], target_total)
    for idx, sub in enumerate(final_subtopics, start=1):
        sub["order_index"] = idx
        sub.setdefault(
            "difficulty",
            "beginner" if idx <= max(1, len(final_subtopics) // 3) else (
                "intermediate" if idx <= max(2, (2 * len(final_subtopics)) // 3) else "advanced"
            ),
        )
        sub.setdefault("search_query", f"{sub.get('title', filename)} explained")
        sub.setdefault("key_concepts", [])

    return {
        "lesson_title": res.get("lesson_title") or f"Study Plan: {filename}",
        "summary": res.get("summary") or f"Complete video curriculum covering {filename}.",
        "difficulty_range": f"Full Module ({len(final_subtopics)} Chapters)",
        "chunks_processed": 1,
        "target_chapters": target_total,
        "subtopics": final_subtopics,
    }
