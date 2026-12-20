"""Breaks a student's topic into logically ordered beginner-to-advanced subtopics."""

from typing import Any

from app.config import get_settings
from app.modules.cache_service import cache_get, cache_set
from app.modules.gemini_client import GeminiNotConfiguredError, generate_json
from app.modules.language_utils import get_language_name, normalize_lang_code


SYSTEM_PROMPT = (
    "You are a fast, precise curriculum designer. "
    "Break any topic into 4 focused, logically ordered subtopics from beginner fundamentals to mastery. "
    "No extra unnecessary topics. Write ALL text in clear ENGLISH only. Return ONLY valid JSON."
)


def analyse_topic(topic: str, language: str = "en") -> dict[str, Any]:
    """Use Gemini API to decompose a topic into 4 focused ordered subtopics (cached & English-only)."""
    settings = get_settings()
    if not settings.has_gemini:
        raise GeminiNotConfiguredError(
            "GEMINI_API_KEY is missing. Live topic decomposition requires a Gemini API key."
        )

    lang_code = normalize_lang_code(language)
    lang_name = get_language_name(lang_code)
    cache_key = f"plan:{lang_code}:{topic.strip().lower()}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached

    query_lang_instruction = (
        "End every search_query with 'explained'."
        if lang_code == "en"
        else f"End every search_query with 'explained in {lang_name}' so YouTube returns videos spoken in {lang_name} only."
    )

    prompt = f"""
Decompose this topic into EXACTLY 4 crisp, exam-ready subtopics with ZERO fluff.

Topic: "{topic}"
Selected Video Language: "{lang_name}"

RULES:
- ALL text (lesson_title, summary, subtopic titles, descriptions, key_concepts) MUST be in ENGLISH ONLY.
- Anchor every search_query directly to "{topic}" to avoid irrelevant videos.
- {query_lang_instruction}

Return ONLY JSON:
{{
  "lesson_title": "Concise English title",
  "summary": "1-2 sentence English overview",
  "difficulty_range": "Beginner to Advanced",
  "subtopics": [
    {{
      "order_index": 1,
      "title": "Short English title",
      "description": "1 concise sentence in English",
      "difficulty": "beginner | intermediate | advanced",
      "search_query": "Tight YouTube search query anchored to the topic",
      "key_concepts": ["term 1", "term 2", "term 3"]
    }}
  ]
}}
"""
    data = generate_json(prompt, system_instruction=SYSTEM_PROMPT, temperature=0.1)
    subtopics = (data.get("subtopics") or [])[:4]
    for idx, sub in enumerate(subtopics, start=1):
        sub["order_index"] = idx
        sub.setdefault("difficulty", "beginner" if idx <= 1 else ("intermediate" if idx <= 3 else "advanced"))
        sub.setdefault("search_query", f"{topic} {sub.get('title', '')} explained")
        sub.setdefault("key_concepts", [])
    data["subtopics"] = subtopics
    cache_set(cache_key, data, ttl_seconds=3600)
    return data
