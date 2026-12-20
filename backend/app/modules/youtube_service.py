"""YouTube Data API v3 integration for discovering embeddable educational videos."""

import re
import time
from typing import Any

import httpx

from app.config import get_settings
from app.modules.cache_service import cache_get, cache_set
from app.modules.language_utils import (
    SUPPORTED_LANGUAGES,
    get_language_name,
    matches_target_language,
    normalize_lang_code,
)

YOUTUBE_API_BASE = "https://www.googleapis.com/youtube/v3"

# Shared persistent HTTP client with connection pooling (avoids slow TLS handshakes per call)
_HTTP_CLIENT = httpx.Client(
    timeout=httpx.Timeout(connect=6.0, read=10.0, write=6.0, pool=6.0),
    limits=httpx.Limits(max_keepalive_connections=12, max_connections=20),
)


class YouTubeNotConfiguredError(RuntimeError):
    """Raised when YOUTUBE_API_KEY is missing."""


def _format_youtube_error(resp: httpx.Response) -> str:
    """Return a clean, actionable error message WITHOUT exposing the API key."""
    reason = ""
    try:
        err = resp.json().get("error", {})
        reason = err.get("message") or ""
    except Exception:
        pass

    if resp.status_code == 403:
        return (
            f"YouTube Data API v3 returned 403 Forbidden ({reason or 'PERMISSION_DENIED'}). "
            "In Google Cloud Console -> APIs & Services -> Library, enable 'YouTube Data API v3' "
            "for this API key's project, and check API/Application restrictions under Credentials."
        )
    if resp.status_code == 400:
        return f"YouTube Data API v3 returned 400 Bad Request ({reason or 'Invalid API key or parameters'})."
    if resp.status_code == 429:
        return "YouTube Data API v3 quota/rate limit exceeded. Please wait or check your quota in Google Cloud Console."
    return f"YouTube Data API v3 request failed with HTTP {resp.status_code} ({reason or 'unknown error'})."


def parse_iso8601_duration(duration: str) -> int:
    """Convert ISO 8601 duration (e.g. PT1H2M10S) into seconds."""
    if not duration:
        return 0
    pattern = re.compile(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?")
    match = pattern.match(duration)
    if not match:
        return 0
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds


def _get_with_retry(client: httpx.Client, url: str, params: dict[str, Any], retries: int = 2) -> httpx.Response:
    last_exc: Exception | None = None
    for attempt in range(retries):
        try:
            return client.get(url, params=params)
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_exc = exc
            if attempt < retries - 1:
                time.sleep(0.5)
                continue
            raise RuntimeError(
                "Network/SSL timeout while contacting YouTube Data API v3. Please check your internet connection and try again."
            ) from last_exc
    raise RuntimeError("Failed to contact YouTube Data API v3.") from last_exc


def search_educational_videos(
    query: str,
    max_results: int = 5,
    language: str = "en",
) -> list[dict[str, Any]]:
    """Search YouTube Data API v3 for embeddable educational videos and fetch full metadata."""
    settings = get_settings()
    if not settings.has_youtube:
        raise YouTubeNotConfiguredError(
            "YOUTUBE_API_KEY is missing. Live video discovery requires a YouTube Data API v3 key."
        )

    lang_code = normalize_lang_code(language)
    lang_hint = SUPPORTED_LANGUAGES[lang_code]["query_hint"]
    effective_query = query.strip()
    if lang_code != "en" and get_language_name(lang_code).lower() not in effective_query.lower():
        effective_query = f"{effective_query} {lang_hint}"

    cache_key = f"yt:{lang_code}:{max_results}:{effective_query.lower()}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached

    search_params = {
        "key": settings.youtube_api_key,
        "part": "snippet",
        "q": effective_query,
        "type": "video",
        # Fetch extra candidates so strict language/duration filtering still returns clean matches
        "maxResults": min(max(max_results * 2, 6), 10),
        "videoEmbeddable": "true",
        "safeSearch": "strict",
        "relevanceLanguage": lang_code,
        "videoDuration": "medium",  # 4-20 min educational sweet spot
    }

    search_resp = _get_with_retry(_HTTP_CLIENT, f"{YOUTUBE_API_BASE}/search", search_params)
    if search_resp.status_code != 200:
        raise RuntimeError(_format_youtube_error(search_resp))
    search_items = search_resp.json().get("items", [])

    video_ids = [
        item["id"]["videoId"]
        for item in search_items
        if item.get("id", {}).get("videoId")
    ]
    if not video_ids:
        return []

    details_params = {
        "key": settings.youtube_api_key,
        "part": "snippet,contentDetails,status,statistics",
        "id": ",".join(video_ids),
    }
    details_resp = _get_with_retry(_HTTP_CLIENT, f"{YOUTUBE_API_BASE}/videos", details_params)
    if details_resp.status_code != 200:
        raise RuntimeError(_format_youtube_error(details_resp))
    detail_items = details_resp.json().get("items", [])

    results: list[dict[str, Any]] = []
    for item in detail_items:
        vid = item.get("id", "")
        snippet = item.get("snippet", {})
        content = item.get("contentDetails", {})
        status = item.get("status", {})
        stats = item.get("statistics", {})

        thumbs = snippet.get("thumbnails", {})
        thumb_url = (
            thumbs.get("high", {}).get("url")
            or thumbs.get("medium", {}).get("url")
            or thumbs.get("default", {}).get("url")
            or ""
        )

        duration_seconds = parse_iso8601_duration(content.get("duration", ""))
        embeddable = bool(status.get("embeddable", True))
        audio_lang = snippet.get("defaultAudioLanguage") or snippet.get("defaultLanguage") or ""

        # Skip shorts/teasers (<60s) or excessively long recordings (>40m)
        if duration_seconds < 60 or duration_seconds > 2400:
            continue

        candidate = {
            "video_id": vid,
            "title": snippet.get("title", "Untitled"),
            "channel_name": snippet.get("channelTitle", "Unknown Channel"),
            "url": f"https://www.youtube.com/watch?v={vid}",
            "thumbnail_url": thumb_url,
            "duration_seconds": duration_seconds,
            "description": (snippet.get("description") or "")[:1500],
            "language": audio_lang or lang_code,
            "audio_language": audio_lang,
            "category_id": str(snippet.get("categoryId") or ""),
            "source_type": "youtube",
            "embeddable": embeddable,
            "view_count": int(stats.get("viewCount", 0) or 0),
            "like_count": int(stats.get("likeCount", 0) or 0),
            "published_at": snippet.get("publishedAt", ""),
            "caption_available_hint": content.get("caption") == "true",
        }

        lang_ok, lang_reason = matches_target_language(candidate, lang_code)
        candidate["language_match"] = lang_ok
        candidate["language_match_reason"] = lang_reason
        results.append(candidate)

    # Keep matching-language videos first; drop non-matching if we already have matches
    matched = [r for r in results if r["language_match"]]
    if matched:
        matched.sort(key=lambda x: (not x["embeddable"], -x["view_count"]))
        final = matched[:max_results]
    else:
        # If none strictly matched (e.g. missing audio metadata on regional upload), return all flagged
        results.sort(key=lambda x: (not x["embeddable"], -x["view_count"]))
        final = results[:max_results]

    cache_set(cache_key, final, ttl_seconds=3600)
    return final
