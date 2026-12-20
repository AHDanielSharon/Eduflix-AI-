# EDUFLIX AI — Production Launch Checklist

This checklist covers everything needed to safely deploy EDUFLIX AI to real students.

## 1. Rotate Your API Keys (Do This First!)
Because API keys were pasted in chat during development:
1. **Gemini API Key:** Go to Google AI Studio → delete the old key → create a new key.
2. **YouTube Data API v3 Key:** Go to Google Cloud Console → *APIs & Services* → *Credentials* → regenerate/replace the key, restrict **API restrictions** to *YouTube Data API v3*, and restrict **Application restrictions** to your backend server IP.
3. Update `backend/.env` (or your cloud host's environment variables) with the new keys.

## 2. Database (SQLite → PostgreSQL)
EDUFLIX AI uses portable SQLAlchemy 2.0 models (including the persistent `cache_entries`, `bookmarks`, and `flashcards` tables):
1. Provision a PostgreSQL database (Supabase, Neon, Render, or Railway).
2. Install `psycopg[binary]` in the backend environment.
3. Set `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME`.

## 3. Deploy Backend (Render / Railway / Fly.io)
- Root directory: `backend`
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT` (also defined in `backend/Procfile`)
- Required environment variables:
  - `GEMINI_API_KEY`
  - `GEMINI_MODEL=gemini-3.8-flash`
  - `YOUTUBE_API_KEY`
  - `DATABASE_URL`
  - `CORS_ORIGINS=https://your-frontend-domain.com`

## 4. Deploy Frontend (Vercel / Netlify)
- Root directory: `frontend`
- Build command: `npm run build`
- Output directory: `dist`
- Proxy/API base: Point `/api` requests to your deployed backend URL (e.g., via Vercel `rewrites` or Netlify `_redirects`).

## 5. Already Built-In Protections
- Persistent two-tier cache (`cache_service.py` + `cache_entries` table) to protect YouTube's 10,000 units/day quota across restarts.
- Sliding-window IP rate limiter (`rate_limiter.py`) on generation, notes upload, AI tutor, quiz, and flashcard endpoints.
- Strict YouTube non-educational category & music/cover-song blocking (`fast_ranker.py`).
- Privacy Policy & Terms of Use modal (`Footer.jsx`).
- OpenGraph/WhatsApp preview meta tags & SVG favicon (`frontend/index.html`).
