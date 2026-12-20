"""Permitted YouTube transcript/caption retrieval using youtube-transcript-api."""

from typing import Any


def fetch_transcript(video_id: str, languages: list[str] | None = None) -> dict[str, Any]:
    """
    Retrieve publicly available/permitted captions for a YouTube video.
    Handles missing/disabled transcripts gracefully without crashing the pipeline.
    """
    langs = languages or ["en", "en-US", "en-GB"]
    # Deduplicate while preserving order
    dedup_langs: list[str] = []
    for l in langs:
        if l and l not in dedup_langs:
            dedup_langs.append(l)
    langs = dedup_langs
    try:
        from youtube_transcript_api import YouTubeTranscriptApi

        # Support both newer (>=1.0) and older (0.6.x) youtube-transcript-api signatures
        if hasattr(YouTubeTranscriptApi, "get_transcript"):
            entries = YouTubeTranscriptApi.get_transcript(video_id, languages=langs)
            normalized = [
                {
                    "start": float(item.get("start", 0.0)),
                    "duration": float(item.get("duration", 0.0)),
                    "text": str(item.get("text", "")).replace("\n", " ").strip(),
                }
                for item in entries
            ]
        else:
            api = YouTubeTranscriptApi()
            fetched = api.fetch(video_id, languages=langs)
            normalized = [
                {
                    "start": float(getattr(item, "start", 0.0)),
                    "duration": float(getattr(item, "duration", 0.0)),
                    "text": str(getattr(item, "text", "")).replace("\n", " ").strip(),
                }
                for item in fetched
            ]

        full_text = " ".join(seg["text"] for seg in normalized if seg["text"])
        return {
            "available": bool(normalized),
            "entries": normalized,
            "full_text": full_text,
            "excerpt": full_text[:1200],
            "error": None,
        }
    except Exception as exc:
        return {
            "available": False,
            "entries": [],
            "full_text": "",
            "excerpt": "",
            "error": f"Transcript unavailable: {type(exc).__name__}",
        }
