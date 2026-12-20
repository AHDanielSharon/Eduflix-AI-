"""Smart video segment selector using transcripts/timestamps + optional FFmpeg helper for owned files."""

import shutil
import subprocess
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.modules.gemini_client import generate_json


def _format_ts(seconds: int) -> str:
    m, s = divmod(max(0, int(seconds)), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def _build_timestamped_transcript(entries: list[dict[str, Any]], max_chars: int = 9000) -> str:
    lines: list[str] = []
    total_len = 0
    for entry in entries:
        line = f"[{_format_ts(int(entry['start']))}] {entry['text']}"
        if total_len + len(line) > max_chars:
            break
        lines.append(line)
        total_len += len(line) + 1
    return "\n".join(lines)


def _extract_snippet(entries: list[dict[str, Any]], start_sec: int, end_sec: int, max_chars: int = 600) -> str:
    matched = [
        e["text"]
        for e in entries
        if (e["start"] + e.get("duration", 0)) >= start_sec and e["start"] <= end_sec
    ]
    return " ".join(matched)[:max_chars]


def select_best_segment(
    topic: str,
    subtopic_title: str,
    key_concepts: list[str],
    candidate: dict[str, Any],
    transcript_entries: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Identify the most educational start/end segment inside a video for a subtopic.
    Uses Gemini over timestamped transcripts when available.
    """
    settings = get_settings()
    duration = int(candidate.get("duration_seconds") or 0)
    fallback_end = min(duration, 240) if duration > 0 else 180

    if transcript_entries and settings.has_gemini:
        ts_text = _build_timestamped_transcript(transcript_entries)
        prompt = f"""
You are selecting the single most useful continuous segment from an educational video.

Main Topic: "{topic}"
Target Subtopic: "{subtopic_title}"
Key Concepts: {key_concepts}
Video Title: "{candidate.get('title', '')}"
Total Video Duration: {duration} seconds ({_format_ts(duration)})

Timestamped Transcript:
{ts_text}

Select the exact best start and end timestamps (in seconds) that genuinely explain the target subtopic without irrelevant intros, sponsor reads, or outros.
Target length: 60 to 300 seconds when possible.
ALWAYS write chapter_title, summary, and key_points in clear ENGLISH ONLY (even if the video transcript is in Hindi, Tamil, Kannada, Telugu, or Malayalam).

Return ONLY JSON:
{{
  "start_seconds": 0,
  "end_seconds": 180,
  "chapter_title": "Crisp chapter title matching what this segment teaches",
  "summary": "2-sentence summary of what the student learns in this segment",
  "key_points": ["point 1", "point 2", "point 3"]
}}
"""
        try:
            seg = generate_json(prompt, temperature=0.1)
            start = max(0, int(seg.get("start_seconds", 0)))
            end = int(seg.get("end_seconds", fallback_end))
            if duration > 0:
                end = min(end, duration)
            if end <= start + 15:
                start = 0
                end = fallback_end
            snippet = _extract_snippet(transcript_entries, start, end)
            return {
                "start_seconds": start,
                "end_seconds": end,
                "duration_seconds": max(1, end - start),
                "chapter_title": seg.get("chapter_title") or subtopic_title,
                "summary": seg.get("summary") or f"Focused segment covering {subtopic_title}.",
                "key_points": seg.get("key_points") or key_concepts[:3],
                "transcript_snippet": snippet,
            }
        except Exception:
            pass

    # Honest fallback when transcript or Gemini isn't available for exact segmentation
    snippet = _extract_snippet(transcript_entries, 0, fallback_end) if transcript_entries else ""
    return {
        "start_seconds": 0,
        "end_seconds": fallback_end,
        "duration_seconds": max(1, fallback_end),
        "chapter_title": subtopic_title,
        "summary": (
            f"Opening section selected from '{candidate.get('title', 'source video')}' "
            f"(exact timestamp segmentation unavailable because transcript/AI analysis was limited)."
        ),
        "key_points": key_concepts[:3],
        "transcript_snippet": snippet,
    }


def merge_licensed_segments_ffmpeg(
    clips: list[dict[str, Any]],
    output_path: str | Path,
) -> dict[str, Any]:
    """
    Optional FFmpeg helper strictly for LICENSED or USER-OWNED local video files.
    Never use on copyrighted third-party streaming videos.

    Each item in `clips` must contain: {"path": str, "start_seconds": int, "end_seconds": int}
    """
    if not shutil.which("ffmpeg"):
        return {
            "ok": False,
            "error": "FFmpeg is not installed on this system.",
        }

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    temp_dir = out.parent / ".eduflix_tmp_clips"
    temp_dir.mkdir(parents=True, exist_ok=True)
    clip_files: list[Path] = []

    try:
        for idx, clip in enumerate(clips):
            src = Path(clip["path"])
            if not src.exists():
                return {"ok": False, "error": f"Licensed source file not found: {src}"}
            start = max(0, int(clip.get("start_seconds", 0)))
            end = int(clip.get("end_seconds", start + 30))
            part = temp_dir / f"part_{idx:03d}.mp4"
            cmd = [
                "ffmpeg", "-y", "-ss", str(start), "-to", str(end),
                "-i", str(src), "-c", "copy", str(part),
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            clip_files.append(part)

        concat_file = temp_dir / "concat.txt"
        concat_file.write_text(
            "\n".join(f"file '{p.as_posix()}'" for p in clip_files),
            encoding="utf-8",
        )
        merge_cmd = [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", str(concat_file), "-c", "copy", str(out),
        ]
        subprocess.run(merge_cmd, check=True, capture_output=True)
        return {"ok": True, "output_path": str(out), "segment_count": len(clip_files)}
    except subprocess.CalledProcessError as exc:
        return {"ok": False, "error": f"FFmpeg failed: {exc.stderr.decode(errors='ignore')[:400]}"}
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
