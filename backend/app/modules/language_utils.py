"""Language definitions, detection, and strict filtering helpers."""

import re

SUPPORTED_LANGUAGES: dict[str, dict[str, str]] = {
    "en": {"code": "en", "name": "English", "native": "English", "query_hint": "in english"},
    "hi": {"code": "hi", "name": "Hindi", "native": "हिन्दी", "query_hint": "in hindi"},
    "ta": {"code": "ta", "name": "Tamil", "native": "தமிழ்", "query_hint": "in tamil"},
    "kn": {"code": "kn", "name": "Kannada", "native": "ಕನ್ನಡ", "query_hint": "in kannada"},
    "te": {"code": "te", "name": "Telugu", "native": "తెలుగు", "query_hint": "in telugu"},
    "ml": {"code": "ml", "name": "Malayalam", "native": "മലയാളം", "query_hint": "in malayalam"},
}

SCRIPT_PATTERNS: dict[str, re.Pattern[str]] = {
    "hi": re.compile(r"[\u0900-\u097F]"),  # Devanagari
    "ta": re.compile(r"[\u0B80-\u0BFF]"),  # Tamil
    "kn": re.compile(r"[\u0C80-\u0CFF]"),  # Kannada
    "te": re.compile(r"[\u0C00-\u0C7F]"),  # Telugu
    "ml": re.compile(r"[\u0D00-\u0D7F]"),  # Malayalam
}

EXPLICIT_TAG_PATTERNS: dict[str, re.Pattern[str]] = {
    "hi": re.compile(r"\b(hindi|हिन्दी|हिंदी|hinglish|in hindi|hindi explanation)\b", re.IGNORECASE),
    "ta": re.compile(r"\b(tamil|தமிழ்|in tamil|tamil explanation)\b", re.IGNORECASE),
    "kn": re.compile(r"\b(kannada|ಕನ್ನಡ|in kannada|kannada explanation)\b", re.IGNORECASE),
    "te": re.compile(r"\b(telugu|తెలుగు|in telugu|telugu explanation)\b", re.IGNORECASE),
    "ml": re.compile(r"\b(malayalam|മലയാളം|in malayalam|malayalam explanation)\b", re.IGNORECASE),
}


def normalize_lang_code(code: str | None) -> str:
    if not code:
        return "en"
    base = code.strip().lower().split("-")[0].split("_")[0]
    return base if base in SUPPORTED_LANGUAGES else "en"


def get_language_name(code: str | None) -> str:
    return SUPPORTED_LANGUAGES[normalize_lang_code(code)]["name"]


def matches_target_language(video: dict, target_lang: str) -> tuple[bool, str]:
    """
    Strictly check whether a YouTube candidate matches the student's chosen video language.
    Returns (is_match, reason).
    """
    target = normalize_lang_code(target_lang)
    target_name = get_language_name(target)

    audio_lang_raw = (video.get("audio_language") or video.get("language") or "").strip().lower()
    audio_base = audio_lang_raw.split("-")[0].split("_")[0] if audio_lang_raw else ""

    text = f"{video.get('title', '')} {video.get('channel_name', '')} {(video.get('description') or '')[:400]}"

    # Detect scripts & explicit language labels present in title/channel/description
    detected_scripts = [code for code, pat in SCRIPT_PATTERNS.items() if pat.search(text)]
    detected_tags = [code for code, pat in EXPLICIT_TAG_PATTERNS.items() if pat.search(text)]

    if target == "en":
        # Reject if metadata explicitly indicates a non-English audio language
        if audio_base and audio_base != "en" and audio_base != "zxx":
            return False, f"Audio language is '{audio_base}', expected English."
        # Reject if title/desc contains non-Latin Indian scripts
        if detected_scripts:
            return False, f"Contains {get_language_name(detected_scripts[0])} script; expected English."
        # Reject if title/desc explicitly says it's in Hindi/Tamil/Kannada/Telugu/Malayalam
        if detected_tags:
            return False, f"Tagged as {get_language_name(detected_tags[0])}; expected English."
        return True, "Matches English."

    # Non-English target (hi, ta, kn, te, ml)
    other_scripts = [c for c in detected_scripts if c != target]
    other_tags = [c for c in detected_tags if c != target]

    if audio_base == target:
        return True, f"Audio metadata confirmed as {target_name}."
    if target in detected_scripts or target in detected_tags:
        if not other_scripts:
            return True, f"Title/description confirms {target_name}."

    if audio_base and audio_base not in (target, "zxx"):
        return False, f"Audio language is '{audio_base}', expected {target_name}."
    if other_scripts:
        return False, f"Contains {get_language_name(other_scripts[0])} script; expected {target_name}."
    if other_tags:
        return False, f"Tagged as {get_language_name(other_tags[0])}; expected {target_name}."

    # Ambiguous metadata with no target language marker -> reject strictly for non-English requests
    return False, f"Could not verify video is spoken in {target_name}."
