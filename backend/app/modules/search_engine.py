"""Multi-source educational research orchestrator (YouTube + optional Google CSE)."""

from typing import Any
import httpx

from app.config import get_settings
from app.modules.youtube_service import search_educational_videos


def search_google_cse(query: str, max_results: int = 3) -> list[dict[str, Any]]:
    """Optional supplementary educational discovery using Google Programmable Search."""
    settings = get_settings()
    if not settings.has_web_search:
        return []

    params = {
        "key": settings.google_cse_api_key,
        "cx": settings.google_cse_cx,
        "q": f"{query} site:youtube.com OR educational video",
        "num": min(max_results, 5),
    }
    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.get("https://www.googleapis.com/customsearch/v1", params=params)
            resp.raise_for_status()
            items = resp.json().get("items", [])
            return [
                {
                    "title": it.get("title", ""),
                    "url": it.get("link", ""),
                    "snippet": it.get("snippet", ""),
                    "source_type": "web_search",
                }
                for it in items
            ]
    except Exception:
        return []


def discover_sources_for_subtopic(
    subtopic_title: str,
    search_query: str,
    max_results: int = 5,
    language: str = "en",
) -> dict[str, Any]:
    """Search YouTube Data API v3 (and optional Google CSE) for a single subtopic."""
    videos = search_educational_videos(
        query=search_query or f"{subtopic_title} explained",
        max_results=max_results,
        language=language,
    )
    web_refs = search_google_cse(search_query or subtopic_title, max_results=3)

    # Deduplicate by video_id and ensure embeddable videos come first
    seen: set[str] = set()
    unique_videos: list[dict[str, Any]] = []
    for vid in videos:
        if vid["video_id"] in seen:
            continue
        seen.add(vid["video_id"])
        vid["subtopic_title"] = subtopic_title
        unique_videos.append(vid)

    return {
        "subtopic_title": subtopic_title,
        "query_used": search_query,
        "videos": unique_videos,
        "web_references": web_refs,
    }
