"""Arranges selected segments in logical prerequisite order and verifies subtopic coverage."""

from typing import Any

DIFFICULTY_RANK = {"beginner": 1, "intermediate": 2, "advanced": 3}


def sequence_lesson(
    subtopics: list[dict[str, Any]],
    selected_segments: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Order segments strictly from beginner prerequisites -> intermediate -> advanced,
    aligning with the curriculum subtopic sequence and checking for missing coverage.
    """
    subtopic_order = {
        s["title"].lower(): (s.get("order_index", 999), DIFFICULTY_RANK.get(s.get("difficulty", "beginner"), 2))
        for s in subtopics
    }

    ordered = sorted(
        selected_segments,
        key=lambda seg: subtopic_order.get(
            seg.get("subtopic_title", "").lower(),
            (seg.get("order_index", 999), DIFFICULTY_RANK.get(seg.get("difficulty", "intermediate"), 2)),
        ),
    )

    covered_titles = {seg.get("subtopic_title", "").lower() for seg in ordered}
    missing_subtopics: list[str] = []
    for sub in subtopics:
        is_cov = sub["title"].lower() in covered_titles
        sub["is_covered"] = is_cov
        if not is_cov:
            missing_subtopics.append(sub["title"])

    # Assign sequential order_index and smooth transition notes
    total_duration = 0
    for idx, seg in enumerate(ordered, start=1):
        seg["order_index"] = idx
        total_duration += int(seg.get("duration_seconds", 0))
        if idx == 1:
            seg["transition_note"] = "Lesson introduction — building the foundational concept first."
        else:
            prev_title = ordered[idx - 2].get("subtopic_title", "the previous section")
            seg["transition_note"] = f"Builds on '{prev_title}' to advance into '{seg.get('subtopic_title', '')}'."

    return {
        "segments": ordered,
        "total_duration_seconds": total_duration,
        "coverage_verified": len(missing_subtopics) == 0 and len(ordered) > 0,
        "coverage_report": {
            "total_subtopics": len(subtopics),
            "covered_count": len(subtopics) - len(missing_subtopics),
            "missing_subtopics": missing_subtopics,
        },
    }
