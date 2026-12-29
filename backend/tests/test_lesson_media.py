import io
import unittest
from unittest.mock import patch

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject

from app.modules.notes_parser import extract_notes_with_metadata


def diagram_pdf():
    writer = PdfWriter()
    for _ in range(120):
        writer.add_blank_page(300, 300)
    page = writer.add_blank_page(300, 300)
    stream = DecodedStreamObject()
    stream.set_data(b"1 0 0 rg 20 120 50 50 re f 0 0 1 rg 220 120 50 50 re f "
                    b"0 0 0 rg 75 145 m 210 145 l S 210 145 m 198 152 l 198 138 l h f")
    page[NameObject("/Contents")] = writer._add_object(stream)
    data = io.BytesIO()
    writer.write(data)
    return data.getvalue()


class MediaTests(unittest.TestCase):
    @patch("app.modules.lesson_media.read_visual_pages", return_value=["Red to blue"])
    def test_visual_after_120(self, read):
        result = extract_notes_with_metadata("notes.pdf", diagram_pdf())
        self.assertEqual(result["unit_count"], 121)
        self.assertEqual(result["text"], "[Page 121]\nRed to blue")
        read.assert_called_once()

    @patch("app.modules.lesson_media.read_visual_pages", side_effect=ValueError)
    def test_missing_visual_is_reported(self, read):
        with self.assertRaisesRegex(ValueError, "121"):
            extract_notes_with_metadata("notes.pdf", diagram_pdf())

    @patch("app.modules.lesson_media.narrate", return_value=b"RIFFtest")
    def test_narration_route(self, narrate):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from app.api.routes import router

        app = FastAPI()
        app.include_router(router)
        client = TestClient(app)
        path = "/api/revision-video/narrate"
        response = client.post(path, json={"text": "A worked example."})
        self.assertEqual(response.headers["content-type"], "audio/wav")
        self.assertEqual(response.content, b"RIFFtest")
        narrate.assert_called_once_with("A worked example.", "Kore")
        self.assertEqual(client.post(path, json={"text": ""}).status_code, 422)

    @patch("app.modules.notes_parser.get_settings")
    @patch("app.modules.notes_parser._analyse_single_chunk")
    def test_full_topic_plan(self, analyse, settings):
        from app.modules.notes_parser import analyse_uploaded_notes
        source = "Z" * 50000
        def plan(chunk, index, *args):
            return {"subtopics": [{"title": f"Topic {index}.{i}"} for i in range(4)]}
        analyse.side_effect = plan
        result = analyse_uploaded_notes(source, "test.txt")
        self.assertEqual(len(result["subtopics"]), 16)
        self.assertEqual(sum(len(c.args[0]) for c in analyse.call_args_list), len(source))
