"""Generates concise spaced-repetition Q&A flashcards for fast exam recall."""

from typing import Any

from app.config import get_settings
from app.modules.gemini_client import generate_json


def generate_lesson_flashcards(
    topic: str,
    lesson_summary: str,
    segments: list[dict[str, Any]],
    source_notes_text: str = "",
    is_demo: bool = False,
) -> list[dict[str, str]]:
    settings = get_settings()
    if settings.has_gemini and not is_demo:
        chapters = "\n".join(
            f"- Ch {i+1}: {s.get('chapter_title','')} | {s.get('summary','')} | Key points: {s.get('key_points',[])}"
            for i, s in enumerate(segments)
        )
        notes_block = ""
        if source_notes_text and source_notes_text.strip():
            notes_block = f"\nUploaded Notes Context:\n\"\"\"\n{source_notes_text[:15000]}\n\"\"\"\n"

        count = min(14, max(8, len(segments) * 2))
        prompt = f"""
Create {count} crisp, high-yield spaced-repetition flashcards for active recall before an exam.
Write ALL text in clear ENGLISH ONLY. NEVER use LaTeX or $ math symbols; use plain Unicode text (e.g. x², H₂O, →).

Topic: "{topic}"
Overview: {lesson_summary}
{notes_block}
Chapters:
{chapters}

Return ONLY a JSON array:
[
  {{
    "front": "Short sharp question or prompt (max 20 words)",
    "back": "Clear, exact answer with key technical terms (1-3 sentences)",
    "chapter": "Matching chapter title"
  }}
]
"""
        data = generate_json(prompt, temperature=0.25)
        if isinstance(data, list):
            return [
                {
                    "front": str(c.get("front", "")).strip(),
                    "back": str(c.get("back", "")).strip(),
                    "chapter": str(c.get("chapter", "")).strip(),
                }
                for c in data
                if c.get("front") and c.get("back")
            ]
        return []

    # Demo fallback
    return [
        {
            "front": f"What is the core idea of '{s.get('chapter_title', topic)}'?",
            "back": s.get("summary") or f"Key concept covering {s.get('subtopic_title', topic)}.",
            "chapter": s.get("chapter_title", ""),
        }
        for s in segments[:6]
    ]
