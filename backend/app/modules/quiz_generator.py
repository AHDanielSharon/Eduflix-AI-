"""Generates rigorous, exam-grade practice MCQs and short/long-answer questions with marking rubrics."""

from typing import Any

from app.config import get_settings
from app.modules.gemini_client import generate_json


def generate_lesson_quiz(
    topic: str,
    lesson_summary: str,
    segments: list[dict[str, Any]],
    source_notes_text: str = "",
    is_demo: bool = False,
) -> dict[str, Any]:
    settings = get_settings()
    if settings.has_gemini and not is_demo:
        context = "\n".join(
            f"Ch {i+1}: {s.get('chapter_title','')} | Summary: {s.get('summary','')} | "
            f"Points: {s.get('key_points',[])}"
            for i, s in enumerate(segments)
        )
        notes_block = ""
        if source_notes_text and source_notes_text.strip():
            notes_block = f"""
STUDENT'S ACTUAL UPLOADED NOTES (PRIMARY SOURCE — TEST THESE EXACT CONCEPTS):
\"\"\"
{source_notes_text[:20000]}
\"\"\"
"""
        mcq_count = min(14, max(10, len(segments) * 2))

        prompt = f"""
You are a strict university/board exam setter creating a **high-quality practice test** so a student can score FULL MARKS.
Write ALL questions, options, explanations, and model answers in clear ENGLISH ONLY.
NEVER use LaTeX or dollar-sign math syntax ($ or $$ or \\rightarrow). Write formulas in clean plain Unicode text (e.g. x², H₂O, CO₂ → O₂, ≤, ≥, ×).

Topic: "{topic}"
Overview: {lesson_summary}
{notes_block}

Chapters Covered:
{context}

Return ONLY valid JSON:
{{
  "mcqs": [
    {{
      "id": 1,
      "difficulty": "easy | medium | hard",
      "question": "Clear, specific conceptual/application exam question (NO trivial filler!)",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_index": 0,
      "explanation": "Detailed explanation of WHY the correct option is right and why the key distractor is wrong",
      "chapter": "Chapter title"
    }}
  ],
  "short_answers": [
    {{
      "id": 1,
      "marks": 3,
      "question": "Realistic short-answer or analytical exam question",
      "sample_answer": "Full-mark concise model answer containing exact technical terms",
      "marking_points": ["Point 1 (1 mark)", "Point 2 (1 mark)", "Point 3 (1 mark)"],
      "chapter": "Chapter title"
    }}
  ]
}}

STRICT QUALITY RULES:
- Generate EXACTLY {mcq_count} MCQs progressing from foundational (easy) to analytical/tricky exam traps (hard).
- All 4 options must be plausible, similar in length, and technically realistic (NO joke/obvious wrong options).
- Vary `correct_index` evenly across 0, 1, 2, 3 (do NOT always put the answer at index 0!).
- Generate 5 to 6 short-answer / descriptive exam questions (2 to 5 marks each) with exact `marking_points`.
"""
        data = generate_json(prompt, temperature=0.25)
        return {
            "mcqs": data.get("mcqs", []),
            "short_answers": data.get("short_answers", []),
            "is_demo": False,
        }

    # Demo / missing-key fallback
    mcqs = []
    short_answers = []
    for idx, s in enumerate(segments[:5], start=1):
        title = s.get("chapter_title", f"Chapter {idx}")
        kp = (s.get("key_points") or [s.get("summary", title)])[0]
        mcqs.append(
            {
                "id": idx,
                "difficulty": "medium",
                "question": f"[Sample] Which concept is central to '{title}'?",
                "options": [
                    kp[:120],
                    "It is unrelated to the core lesson topic.",
                    "It only occurs outside the system described.",
                    "It skips all prerequisite mechanisms.",
                ],
                "correct_index": 0,
                "explanation": f"In '{title}', a key takeaway is: {kp}",
                "chapter": title,
            }
        )
    for idx, s in enumerate(segments[:3], start=1):
        title = s.get("chapter_title", f"Chapter {idx}")
        short_answers.append(
            {
                "id": idx,
                "marks": 3,
                "question": f"[Sample] Briefly explain the role of '{title}' in {topic}.",
                "sample_answer": s.get("summary", ""),
                "marking_points": ["Core definition (1m)", "Mechanism (1m)", "Example/role (1m)"],
                "chapter": title,
            }
        )

    return {"mcqs": mcqs, "short_answers": short_answers, "is_demo": True}
