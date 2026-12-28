import json
import unittest
from unittest.mock import patch

from app.modules import revision_video_generator as video


def response(ids):
    return {"lessons": [{
        "sources": ids, "name": "Current", "idea": "Charge per second",
        "why": "Current measures flow", "explain": "A charge moves. " * 12,
        "example": "Count the charge crossing a point. " * 4,
        "steps": [{"label": "Measure", "detail": "6 C in 2 s"},
                  {"label": "Divide", "detail": "3 A"}],
        "cue": "Think flow rate.", "practice": "Calculate charge from current.",
        "question": "What flows in one second?", "answer": "Three coulombs."
    }]}


@patch.object(video, "get_settings")
@patch.object(video, "generate_json")
class RevisionTests(unittest.TestCase):
    def test_complete_document_and_section_order(self, generate, settings):
        source = "A long paragraph. " * 2000 + "Last concept"
        received = []

        def teach(prompt, **kwargs):
            passages = json.loads(prompt)["passages"]
            received.extend(passages.values())
            return response(list(map(int, passages)))

        generate.side_effect = teach
        build = video.generate_revision_video_storyboard
        first = build("Test", "", [], source, section=0)
        self.assertGreater(first["section_count"], 1)
        for part in range(1, first["section_count"]):
            build("Test", "", [], source, section=part)
        self.assertEqual("".join(received), source)
        self.assertEqual([s["scene_type"] for s in first["scenes"]],
                         ["concepts", "diagram", "flashcard", "exam_tips"])
        self.assertNotIn(first["scenes"][2]["answer"], first["scenes"][2]["narration"])

    def test_missing_passage_retried(self, generate, settings):
        generate.side_effect = [response([1]), response([1, 2])]
        video.generate_revision_video_storyboard("Test", "", [], "x" * 1500)
        self.assertEqual(generate.call_count, 2)

    def test_reject_incomplete_lesson(self, generate, settings):
        generate.return_value = response([1])
        with self.assertRaises(ValueError):
            video.generate_revision_video_storyboard("Test", "", [], "x" * 1500)
