import os
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import routes
from app.database import Base
from app.modules import notes_parser


class RecoveryTests(unittest.TestCase):
    @patch.object(notes_parser, "get_settings")
    @patch.object(notes_parser, "_analyse_single_chunk")
    def test_replaces_only_failed_section(self, analyse, settings):
        def plan(chunk, index, *args):
            if index == 2:
                raise RuntimeError("503")
            return {"subtopics": [{"title": f"AI topic {index}"}]}
        analyse.side_effect = plan
        text = "\n\n".join(title + "\n" + "x" * 10000
                           for title in ("First", "Magnetic Fields", "Third"))
        data = notes_parser.analyse_uploaded_notes(text, "sample.txt")
        self.assertEqual(data["fallback_sections"], [2])
        self.assertEqual([t["title"] for t in data["subtopics"]],
                         ["AI topic 1", "Magnetic Fields", "AI topic 3"])

    @patch.dict(os.environ, VERCEL="1")
    @patch.object(notes_parser, "get_settings")
    @patch.object(notes_parser, "generate_json", side_effect=RuntimeError("503"))
    @patch.object(routes, "discover_sources_for_subtopic")
    def test_busy_planner_still_returns_playable_lesson(self, discover, generate, settings):
        def search(subtopic_title, **kwargs):
            return {"videos": [dict(
                video_id=subtopic_title.replace(" ", ""), title=subtopic_title + " tutorial",
                language="en", audio_language="en", duration_seconds=300,
                url="https://example.com", embeddable=True, view_count=100000,
                description=subtopic_title + " explained in English",
            )]}
        discover.side_effect = search
        db = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.addCleanup(db.dispose)
        Base.metadata.create_all(db)
        sessions = sessionmaker(bind=db)
        def session():
            with sessions() as current:
                yield current
        app = FastAPI()
        app.include_router(routes.router)
        app.dependency_overrides[routes.get_db] = session
        source = "[Page 1]\nSeries Circuits\nCurrent is the same.\n\n[Page 2]\nParallel Circuits\nVoltage is the same."
        with patch.object(routes, "SessionLocal", sessions), patch.object(routes, "get_settings"):
            result = TestClient(app).post("/api/lessons/generate-from-notes",
                                          files={"file": ("notes.txt", source)})
        self.assertEqual(result.status_code, 200)
        job = result.json()
        self.assertEqual(job["status"], "completed", job.get("error_message"))
        lesson = job["lesson"]
        self.assertEqual(len(lesson["segments"]), 2)
        self.assertFalse(lesson["is_demo"])
        self.assertEqual(lesson["source_notes_text"], source)
        self.assertIn("headings", " ".join(lesson["warnings"]))
