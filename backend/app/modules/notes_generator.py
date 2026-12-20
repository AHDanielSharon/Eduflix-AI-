"""Generates textbook-grade, full-mark exam study notes with tables, diagrams, definitions, formulas & exam Q&A."""

from typing import Any

from app.config import get_settings
from app.modules.gemini_client import generate_json


def notes_to_markdown(topic: str, content: dict[str, Any], is_demo: bool = False) -> str:
    lines = [f"# {topic} — Complete Exam Mastery Notes", ""]
    if is_demo:
        lines.append("> **Note:** Demonstration Mode sample notes. Configure `GEMINI_API_KEY` for live AI-generated notes.")
        lines.append("")

    if content.get("revision_summary"):
        lines.extend(["## Executive Revision Summary", content["revision_summary"], ""])

    if content.get("key_takeaways"):
        lines.append("## High-Yield Exam Takeaways")
        for t in content["key_takeaways"]:
            lines.append(f"- {t}")
        lines.append("")

    if content.get("definitions"):
        lines.append("## Complete Glossary & Key Definitions")
        for d in content["definitions"]:
            lines.append(f"- **{d.get('term', '')}:** {d.get('definition', '')}")
        lines.append("")

    if content.get("formulas"):
        lines.append("## Formulas, Equations & Key Syntax")
        for f in content["formulas"]:
            lines.append(f"- `{f.get('formula', '')}` — {f.get('explanation', '')}")
        lines.append("")

    if content.get("tables"):
        lines.append("## Comparison & Reference Tables")
        for tbl in content["tables"]:
            lines.append(f"### {tbl.get('title', 'Summary Table')}")
            headers = tbl.get("headers") or []
            rows = tbl.get("rows") or []
            if headers:
                lines.append("| " + " | ".join(str(h) for h in headers) + " |")
                lines.append("| " + " | ".join("---" for _ in headers) + " |")
                for row in rows:
                    lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
                lines.append("")

    if content.get("diagrams"):
        lines.append("## Visual Diagrams & Architecture Flows")
        for diag in content["diagrams"]:
            lines.append(f"### {diag.get('title', 'Concept Diagram')}")
            if diag.get("description"):
                lines.append(diag["description"])
            if diag.get("steps"):
                lines.append(" -> ".join(f"[{s.get('label', '')}]" for s in diag["steps"]))
            if diag.get("ascii"):
                lines.extend(["```", diag["ascii"], "```"])
            lines.append("")

    if content.get("chapters"):
        lines.append("## Detailed Chapter-by-Chapter Notes")
        for idx, ch in enumerate(content["chapters"], start=1):
            lines.append(f"### Chapter {idx}: {ch.get('title', '')}")
            if ch.get("summary"):
                lines.append(ch["summary"])
                lines.append("")
            if ch.get("key_points"):
                lines.append("**Key Points:**")
                for kp in ch["key_points"]:
                    lines.append(f"- {kp}")
                lines.append("")
            if ch.get("examples"):
                lines.append(f"**Real-World Example:** {ch['examples'][0]}")
                lines.append("")
            if ch.get("exam_tip"):
                lines.append(f"> **Full-Mark Exam Tip:** {ch['exam_tip']}")
                lines.append("")
            if ch.get("likely_question"):
                lq = ch["likely_question"]
                lines.append(f"**Likely Exam Question:** {lq.get('question', '')}")
                lines.append(f"**Model Answer:** {lq.get('answer', '')}")
                lines.append("")

    return "\n".join(lines).strip()


def generate_lesson_notes(
    topic: str,
    lesson_summary: str,
    segments: list[dict[str, Any]],
    source_notes_text: str = "",
    is_demo: bool = False,
) -> dict[str, Any]:
    settings = get_settings()
    if settings.has_gemini and not is_demo:
        chapters_context = "\n".join(
            f"Ch {i+1}: {s.get('chapter_title','')} | Video: {s.get('video_title','')} | "
            f"Summary: {s.get('summary','')} | Points: {s.get('key_points',[])} | "
            f"Details: {(s.get('transcript_snippet') or '')[:350]}"
            for i, s in enumerate(segments)
        )
        uploaded_section = ""
        if source_notes_text and source_notes_text.strip():
            # Include rich excerpt from the student's actual uploaded PDF/PPTX/DOCX
            uploaded_section = f"""
STUDENT'S ACTUAL UPLOADED NOTES (PRIMARY SOURCE — COVER EVERY IMPORTANT DETAIL, TABLE, DEFINITION, AND DIAGRAM):
\"\"\"
{source_notes_text[:24000]}
\"\"\"
"""

        prompt = f"""
You are a world-class professor writing **FULL-MARK, textbook-grade study notes** that make it genuinely impossible for a student to fail an exam.
Do NOT write vague fluff or 1-line summaries. Write rich, precise, technically accurate, structured notes in clear ENGLISH ONLY.

Topic: "{topic}"
Lesson Overview: {lesson_summary}
{uploaded_section}

Video Lesson Chapters Covered:
{chapters_context}

Return ONLY valid JSON with this exact rich schema:
{{
  "revision_summary": "Comprehensive 4-5 sentence overview tying together every core mechanism and exam angle",
  "key_takeaways": [
    "High-yield exam fact 1 (specific, concrete, memorable)",
    "High-yield exam fact 2",
    "High-yield exam fact 3",
    "High-yield exam fact 4",
    "High-yield exam fact 5"
  ],
  "definitions": [
    {{"term": "Exact technical term", "definition": "Crisp, exam-ready 1-2 sentence definition"}}
  ],
  "formulas": [
    {{"formula": "Equation, rule, syntax, or protocol format (empty array if genuinely none apply)", "explanation": "What each variable/part means"}}
  ],
  "tables": [
    {{
      "title": "Comparison / Summary Table Title (e.g. 'Types of X Compared' or 'Key Protocols & Ports')",
      "headers": ["Aspect", "Type A", "Type B"],
      "rows": [
        ["Purpose", "...", "..."],
        ["Key Feature", "...", "..."],
        ["Example", "...", "..."]
      ]
    }}
  ],
  "diagrams": [
    {{
      "title": "Architecture / Process Flow Diagram Title",
      "description": "1-sentence explanation of what this diagram shows",
      "steps": [
        {{"label": "Step 1 / Node A", "detail": "Brief role (max 10 words)"}},
        {{"label": "Step 2 / Node B", "detail": "Brief role (max 10 words)"}},
        {{"label": "Step 3 / Node C", "detail": "Brief role (max 10 words)"}},
        {{"label": "Step 4 / Node D", "detail": "Brief role (max 10 words)"}}
      ],
      "ascii": "Optional clean ASCII hierarchy/block diagram using +, -, |, > characters (no emojis)"
    }}
  ],
  "chapters": [
    {{
      "title": "Chapter title",
      "summary": "Deep, thorough 3-5 sentence explanation covering exact mechanisms, components, and why it matters",
      "key_points": [
        "Specific, detailed bullet point 1",
        "Specific, detailed bullet point 2",
        "Specific, detailed bullet point 3",
        "Specific, detailed bullet point 4"
      ],
      "examples": ["Concrete real-world example or worked walkthrough"],
      "exam_tip": "Specific trap students fall into or exact wording examiners look for",
      "likely_question": {{
        "question": "A realistic exam question directly testing this chapter",
        "answer": "Concise, full-mark model answer with key terms"
      }}
    }}
  ]
}}

STRICT QUALITY RULES:
- Include AT LEAST 2 rich comparison/reference tables in `tables`.
- Include AT LEAST 2 clear visual flow/architecture diagrams in `diagrams` (both `steps` and a clean `ascii` tree/block diagram where helpful).
- Include 6 to 10 crisp `definitions`.
- Cover EVERY chapter thoroughly — if uploaded notes are present, faithfully extract the exact facts, comparisons, and concepts from the student's uploaded notes!
"""
        content = generate_json(prompt, temperature=0.2)
        md = notes_to_markdown(topic, content, is_demo=False)
        return {"content": content, "markdown": md, "is_demo": False}

    # Demo fallback with full rich schema so UI renders tables & diagrams identically
    chapters = [
        {
            "title": s.get("chapter_title", f"Chapter {i+1}"),
            "summary": s.get("summary", ""),
            "key_points": s.get("key_points", []),
            "examples": [f"Connect '{s.get('subtopic_title', topic)}' to a real exam scenario in {topic}."],
            "exam_tip": "Use exact technical terminology from this chapter in your answer.",
            "likely_question": {
                "question": f"Explain the significance of {s.get('chapter_title', topic)}.",
                "answer": s.get("summary", ""),
            },
        }
        for i, s in enumerate(segments)
    ]
    content = {
        "revision_summary": lesson_summary,
        "key_takeaways": [s.get("subtopic_title", "") for s in segments[:5]],
        "definitions": [
            {"term": s.get("subtopic_title", ""), "definition": s.get("summary", "")}
            for s in segments[:5]
        ],
        "formulas": [],
        "tables": [],
        "diagrams": [
            {
                "title": f"Learning Flow: {topic}",
                "description": "High-level progression of concepts covered in this lesson.",
                "steps": [
                    {"label": s.get("chapter_title", f"Step {i+1}")[:28], "detail": (s.get("summary") or "")[:55]}
                    for i, s in enumerate(segments[:5])
                ],
                "ascii": "",
            }
        ],
        "chapters": chapters,
    }
    md = notes_to_markdown(topic, content, is_demo=True)
    return {"content": content, "markdown": md, "is_demo": True}
