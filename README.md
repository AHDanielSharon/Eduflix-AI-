# EDUFLIX AI

> **One Topic. Every Concept. One Perfect Lesson.**

EDUFLIX AI is a full-stack AI-powered educational platform that turns any topic into a structured, beginner-to-advanced learning experience—researching educational videos, analysing transcripts, scoring relevance, selecting the best timestamp segments, sequencing chapters, and pairing playback with a context-aware AI Teaching Assistant, study notes, and practice quizzes.

---

## Key Features

- **Topic Decomposition (`topic_analyser.py`)** — Uses Google Gemini to break any topic into logically ordered subtopics from foundational concepts to advanced specifics.
- **Multi-Source Discovery (`search_engine.py`, `youtube_service.py`)** — Searches YouTube Data API v3 for embeddable educational videos (plus optional Google Programmable Search).
- **Permitted Transcripts (`transcript_service.py`)** — Retrieves publicly available/permitted captions using `youtube-transcript-api` and degrades gracefully when captions are disabled.
- **Weighted Relevance Scoring (`relevance_analyser.py`)** — Scores candidates with configurable weights:
  - Semantic relevance: **35%**
  - Educational coverage: **25%**
  - Explanation quality: **20%**
  - Source credibility: **10%**
  - Content uniqueness: **10%**
  - Marks unverifiable candidates as `needs_review` and rejects entertainment/irrelevant videos.
  - Never claims factual accuracy is verified merely because an AI model scored the video.
- **Smart Video Segmentation (`segment_selector.py`)** — Selects useful start/end timestamps from available transcripts for embeddable YouTube IFrame playback. Includes an optional `merge_licensed_segments_ffmpeg` helper strictly for licensed or user-owned local files.
- **Automatic Lesson Sequencing (`lesson_sequencer.py`)** — Orders segments from beginner prerequisites to advanced mastery and reports coverage gaps.
- **Real Backend Progress Pipeline** — Live SQLite-backed job tracking (`POST /api/lessons/generate`, `GET /api/jobs/{job_id}`).
- **Continuous Educational Player** — YouTube IFrame API integration with start/end segment playback, playback speed controls, chapter highlighting, previous/next segment, restart, fullscreen, source attribution, and next-segment transition prompts when autoplay is restricted.
- **AI Teaching Assistant (`ai_tutor.py`)** — Grounded Q&A beside the player with quick-action chips (*Explain simply*, *Real-world example*, *Recap previous*, *Exam points*, *Ask 5 MCQs*, *Like a beginner*).
- **Study Notes & Quizzes (`notes_generator.py`, `quiz_generator.py`)** — Chapter-wise notes, definitions, formulas, revision summary, copy & download `.md`, interactive scored MCQs, and short-answer prompts.
- **Honest Demonstration Mode** — When `GEMINI_API_KEY` or `YOUTUBE_API_KEY` is missing, the platform clearly discloses this and runs using explicitly labelled sample curriculum data instead of pretending sample data is live search output.

---

## Project Structure

```
.
├── .env.example
├── backend/
│   ├── requirements.txt
│   ├── .env.example
│   └── app/
│       ├── main.py
│       ├── config.py
│       ├── database.py          # SQLite default, PostgreSQL-ready SQLAlchemy URL
│       ├── models.py
│       ├── schemas.py
│       ├── demo_data.py         # Clearly labelled sample data for Demo Mode
│       ├── api/routes.py
│       └── modules/
│           ├── gemini_client.py
│           ├── topic_analyser.py
│           ├── search_engine.py
│           ├── youtube_service.py
│           ├── transcript_service.py
│           ├── relevance_analyser.py
│           ├── segment_selector.py
│           ├── lesson_sequencer.py
│           ├── ai_tutor.py
│           ├── notes_generator.py
│           └── quiz_generator.py
└── frontend/
    ├── package.json
    ├── vite.config.js
    ├── tailwind.config.js
    └── src/
        ├── api/client.js
        ├── components/
        ├── pages/
        ├── utils/format.js
        └── App.jsx
```

---

## Setup & Running Locally

### 1. Configure Environment Variables

Copy `backend/.env.example` to `backend/.env` and add your keys (never commit `.env`):

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.0-flash
YOUTUBE_API_KEY=your_youtube_data_api_v3_key

# Optional: Google Programmable Search
GOOGLE_CSE_API_KEY=
GOOGLE_CSE_CX=

# Default SQLite (switch to PostgreSQL anytime)
DATABASE_URL=sqlite:///./eduflix.db
```

> If API keys are left blank, EDUFLIX AI automatically enables clearly labelled **Demonstration Mode** so you can explore the full UI and workflow immediately.

### 2. Start Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API docs available at `http://127.0.0.1:8000/docs`.

### 3. Start Frontend (React + Vite)

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173`.

---

## PostgreSQL Migration

Update `DATABASE_URL` in `backend/.env` and install `psycopg[binary]`:

```env
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/eduflix
```

All ORM models use portable SQLAlchemy 2.0 column types (`JSON`, `DateTime(timezone=True)`, `String`, `Text`).

---

## Copyright & Platform Compliance

- EDUFLIX AI uses authorised YouTube embedded playback (`embeddable=true`) with source attribution and start/end parameters.
- It never downloads, modifies, or redistributes copyrighted third-party streaming videos.
- `merge_licensed_segments_ffmpeg()` in `segment_selector.py` is strictly intended for licensed or user-owned local video files.
