"""Generates a complete scene-by-scene storyboard for the interactive AI Last-Minute Revision Video."""

from typing import Any

from app.config import get_settings
from app.modules.gemini_client import generate_json


def _estimate_seconds(narration: str) -> int:
    words = len((narration or "").split())
    # Natural teaching pace ~145 words/min (~2.4 words/sec)
    return max(7, min(35, round(words / 2.4)))


def _clean_text(val: Any) -> Any:
    if isinstance(val, str):
        s = val.replace("$$", "").replace("\\(", "").replace("\\)", "")
        s = s.replace("\\rightarrow", "→").replace("\\to", "→").replace("\\times", "×")
        s = s.replace("\\leq", "≤").replace("\\geq", "≥").replace("\\neq", "≠")
        return s.strip()
    if isinstance(val, list):
        return [_clean_text(x) for x in val]
    if isinstance(val, dict):
        return {k: _clean_text(v) for k, v in val.items()}
    return val


def generate_revision_video_storyboard(
    topic: str,
    lesson_summary: str,
    segments: list[dict[str, Any]],
    source_notes_text: str = "",
    is_demo: bool = False,
) -> dict[str, Any]:
    """
    Create a comprehensive 10-12 scene narrated revision video storyboard
    covering title, core concepts, definitions, diagram, comparison table,
    formulas, flashcards, exam traps, and rapid final recap.
    """
    settings = get_settings()
    if settings.has_gemini and not is_demo:
        chapters_context = "\n".join(
            f"- Ch {i+1}: {s.get('chapter_title','')} | Subtopic: {s.get('subtopic_title','')} | "
            f"Summary: {s.get('summary','')} | Points: {s.get('key_points',[])}"
            for i, s in enumerate(segments)
        )
        notes_block = ""
        if source_notes_text and source_notes_text.strip():
            # Sample across the whole uploaded document evenly (beginning, middle, end) so nothing is missed!
            txt = source_notes_text.strip()
            if len(txt) <= 22000:
                excerpt = txt
            else:
                part = 7000
                mid = len(txt) // 2
                excerpt = (
                    txt[:part]
                    + "\n\n[...MIDDLE OF DOCUMENT...]\n\n"
                    + txt[mid - part // 2 : mid + part // 2]
                    + "\n\n[...END OF DOCUMENT...]\n\n"
                    + txt[-part:]
                )
            notes_block = f"""
UPLOADED STUDY DOCUMENT (PRIMARY SOURCE — COVER EVERYTHING ESSENTIAL):
\"\"\"
{excerpt}
\"\"\"
"""

        prompt = f"""
You are an extraordinary teacher creating a **COMPLETE LAST-MINUTE REVISION VIDEO** storyboard for students about to enter an exam.
The video will be narrated aloud with voice synthesis while showing crisp animated visual slides (definitions, tables, diagrams, formulas, flashcards, and exam traps).

Topic: "{topic}"
Lesson Overview: {lesson_summary}
{notes_block}

Lesson Video Chapters:
{chapters_context}

STRICT RULES:
1. Write EVERYTHING in crystal-clear, natural ENGLISH ONLY.
2. NEVER use LaTeX or dollar-sign math symbols ($ or $$ or \\rightarrow or \\frac). Use clean plain Unicode (e.g. CO₂, H₂O, x², →, ×, ≤, ≥).
3. Every scene MUST have a warm, crisp, teacher-style `narration` (30–65 words) that explains the slide clearly aloud without saying "on this slide" repeatedly.
4. Cover ALL key concepts thoroughly — leave NOTHING essential out!
5. Return 10 to 12 diverse scenes using these exact `scene_type` values:
   - "title" (opening scene, exactly 1)
   - "concepts" (key bullets, 2-3 scenes covering all core topics)
   - "definitions" (3-4 exact glossary definitions)
   - "diagram" (4-5 step visual flow/architecture diagram)
   - "table" (rich comparison/reference table with 3-4 columns and 3-5 rows)
   - "formula" (key equations/rules/syntax — omit only if truly zero rules apply)
   - "flashcard" (2 quick active-recall Q&A scenes)
   - "exam_tips" (common mistakes & full-mark keywords)
   - "recap" (closing rapid summary scene, exactly 1)

Return ONLY valid JSON:
{{
  "title": "Short punchy title for the Revision Video",
  "subtitle": "1-sentence description of what this revision video covers",
  "scenes": [
    {{
      "scene_type": "title",
      "title": "Topic Name",
      "subtitle": "Complete Last-Minute Revision",
      "narration": "Welcome! In the next few minutes, we will revise everything you need to know about...",
      "bullets": ["Goal 1", "Goal 2", "Goal 3"]
    }},
    {{
      "scene_type": "concepts",
      "title": "Core Mechanism",
      "subtitle": "How it works",
      "narration": "...",
      "bullets": ["Clear point 1", "Clear point 2", "Clear point 3", "Clear point 4"]
    }},
    {{
      "scene_type": "definitions",
      "title": "Must-Know Definitions",
      "subtitle": "Exact exam terminology",
      "narration": "...",
      "items": [
        {{"term": "Term 1", "definition": "Crisp 1-sentence definition"}},
        {{"term": "Term 2", "definition": "Crisp 1-sentence definition"}},
        {{"term": "Term 3", "definition": "Crisp 1-sentence definition"}}
      ]
    }},
    {{
      "scene_type": "diagram",
      "title": "Step-by-Step Flow",
      "subtitle": "Visual process overview",
      "narration": "...",
      "steps": [
        {{"label": "Step 1", "detail": "Short clear role"}},
        {{"label": "Step 2", "detail": "Short clear role"}},
        {{"label": "Step 3", "detail": "Short clear role"}},
        {{"label": "Step 4", "detail": "Short clear role"}}
      ]
    }},
    {{
      "scene_type": "table",
      "title": "Key Comparison Table",
      "subtitle": "Quick side-by-side recall",
      "narration": "...",
      "headers": ["Feature", "Type A", "Type B"],
      "rows": [
        ["Purpose", "...", "..."],
        ["Key Trait", "...", "..."],
        ["Example", "...", "..."]
      ]
    }},
    {{
      "scene_type": "formula",
      "title": "Key Rules & Formulas",
      "subtitle": "Remember these exact expressions",
      "narration": "...",
      "items": [
        {{"formula": "Clean Unicode formula or rule", "explanation": "What it means"}}
      ]
    }},
    {{
      "scene_type": "flashcard",
      "title": "Quick Recall Check",
      "subtitle": "Pause and answer mentally!",
      "narration": "...",
      "question": "Short sharp exam question?",
      "answer": "Exact full-mark answer."
    }},
    {{
      "scene_type": "exam_tips",
      "title": "Full-Mark Exam Tips & Traps",
      "subtitle": "Avoid losing easy marks",
      "narration": "...",
      "bullets": ["Tip 1", "Tip 2", "Tip 3"]
    }},
    {{
      "scene_type": "recap",
      "title": "Rapid Final Recap",
      "subtitle": "You are ready for the exam!",
      "narration": "...",
      "bullets": ["Big takeaway 1", "Big takeaway 2", "Big takeaway 3", "Big takeaway 4"]
    }}
  ]
}}
"""
        raw = generate_json(prompt, temperature=0.25)
        cleaned = _clean_text(raw)
        scenes = cleaned.get("scenes") or []
        total_sec = 0
        for idx, sc in enumerate(scenes, start=1):
            sc["index"] = idx
            sc["duration_seconds"] = _estimate_seconds(sc.get("narration", ""))
            total_sec += sc["duration_seconds"]
        return {
            "title": cleaned.get("title") or f"{topic} — Revision Video",
            "subtitle": cleaned.get("subtitle") or "Complete last-minute visual revision",
            "total_duration_seconds": total_sec,
            "scenes": scenes,
            "is_demo": False,
        }

    # Demo fallback storyboard
    demo_scenes = [
        {
            "index": 1,
            "scene_type": "title",
            "title": topic,
            "subtitle": "Complete Last-Minute Revision (Demo Preview)",
            "narration": f"Welcome! In this quick revision video, we will review the core ideas of {topic} step by step.",
            "bullets": [s.get("chapter_title", f"Chapter {i+1}") for i, s in enumerate(segments[:4])],
        },
        {
            "index": 2,
            "scene_type": "diagram",
            "title": "Big-Picture Learning Flow",
            "subtitle": "How every concept connects",
            "narration": "Start with the foundation, follow the core mechanism, and connect everything to real-world examples.",
            "steps": [
                {"label": s.get("chapter_title", f"Step {i+1}")[:24], "detail": (s.get("summary") or "")[:48]}
                for i, s in enumerate(segments[:4])
            ],
        },
        {
            "index": 3,
            "scene_type": "flashcard",
            "title": "Quick Recall Check",
            "subtitle": "Test your memory",
            "narration": f"Quick check: what is the main takeaway of {topic}? Pause for a moment, then check the answer.",
            "question": f"What is the core purpose of {topic}?",
            "answer": lesson_summary or f"Mastering the key principles of {topic}.",
        },
        {
            "index": 4,
            "scene_type": "recap",
            "title": "Rapid Final Recap",
            "subtitle": "Add GEMINI_API_KEY for full AI storyboards",
            "narration": "That wraps up the demo preview. Configure your Gemini API key for a complete, full-length narrated revision video.",
            "bullets": [s.get("subtopic_title", "") for s in segments[:4]],
        },
    ]
    total_sec = 0
    for sc in demo_scenes:
        sc["duration_seconds"] = _estimate_seconds(sc["narration"])
        total_sec += sc["duration_seconds"]

    return {
        "title": f"{topic} — Revision Video (Demo)",
        "subtitle": "Sample preview storyboard",
        "total_duration_seconds": total_sec,
        "scenes": demo_scenes,
        "is_demo": True,
    }
