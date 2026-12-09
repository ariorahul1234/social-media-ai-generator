# Social Media AI Generator

Upload a video, optionally describe it, and get **editable, platform-specific drafts** for **YouTube (Shorts and long-form), Instagram Reels, TikTok and Facebook Reels**: titles, hooks, descriptions/captions, keywords, tags, hashtags, calls to action, pinned-comment ideas and thumbnail/cover text.

The app **listens to** the video (speech-to-text) and **looks at** it (sampled frames), builds an evidence-based content brief, and writes a separate draft per platform. Every field can be edited, copied, or regenerated, and every generation is saved in history until you delete it.

> **Drafts only.** The app never publishes, schedules, or connects to social accounts. It does not promise rankings, views or virality, and it never invents transcript or visual details. If a step could not run, it says so.

![Upload-to-results workflow](docs/IMAGES/system-workflow.svg)

![Dashboard](docs/IMAGES/screenshots/dashboard.png)

| Upload | Results |
|---|---|
| ![Upload screen](docs/IMAGES/screenshots/upload.png) | ![Results screen](docs/IMAGES/screenshots/results.png) |

*Screenshots of the running app in local mock mode. Annotated versions are in the [User Guide](docs/USER_GUIDE.md).*

---

## Contents

- [Features](#features)
- [Tech stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Quick start (local, no API key)](#quick-start-local-no-api-key)
- [Turn on real AI analysis (OpenAI)](#turn-on-real-ai-analysis-openai)
- [Configuration](#configuration)
- [Tests, lint, type-check and build](#tests-lint-type-check-and-build)
- [Run with Docker Compose (PostgreSQL + Redis + Celery)](#run-with-docker-compose-postgresql--redis--celery)
- [Production deployment](#production-deployment)
- [Operating the app](#operating-the-app)
- [Troubleshooting](#troubleshooting)
- [Project structure](#project-structure)
- [What needs external keys or setup](#what-needs-external-keys-or-setup)
- [Known limitations and follow-ups](#known-limitations-and-follow-ups)

Further docs: [User Guide](docs/USER_GUIDE.md) · [Architecture](docs/ARCHITECTURE.md) · [API reference](docs/API.md) · [Original specification](docs/spec/)

---

## Features

- **Upload** with drag-and-drop, client-side checks and a live progress bar (cancelable).
- **Validation**: extension allow-list, MIME, magic bytes, streamed size limit, `ffprobe` (must contain a video stream; configurable min/max duration).
- **Optional context**: topic, audience, output language, tone, campaign notes. Conflicts between your topic and the video are flagged.
- **Background processing** with visible states: `uploaded → queued → processing → analyzed → generating → completed` (or `failed` with a code, message and **Retry**).
- **Real analysis**: FFmpeg audio extraction + evenly spaced frame sampling → OpenAI transcription + multimodal frame analysis (bounded number of low-detail frames).
- **Honest reporting**: transcript and visual status per video (`completed`, `no_audio`, `no_speech`, `unavailable`, `failed`) and a *Limitations* list.
- **Per-platform generation** with typed schemas and validation, automatic repair, and trim-to-fit as a last resort. YouTube Shorts and long-form are separate drafts.
- **Review**: inline editing with live character/item counters, save / discard / revert-to-generated, **copy one field**, **copy all**, export **Markdown/JSON**.
- **Regenerate** a whole platform or a single field (other fields and edits are kept), with optional instructions; **generate more platforms** later from the saved analysis.
- **History** with search, pagination, thumbnails, and **permanent deletion** of the video and all derived data.
- **Accounts** (email + password, JWT), per-user ownership checks on every resource, rate limits and a daily AI job quota.
- **Mock mode** for running everything without credentials (clearly labelled; no fake analysis).
- **Dark "AutoContent" dashboard**: sidebar navigation, global search, stat cards with 14-day trend lines (videos, drafts, success rate, AI jobs — computed from this app's own data, never fake social metrics), workflow overview, quick actions, recent content, popular templates and an activity feed.
- **Templates**: six presets (Gaming, Shorts, Tutorial, Product, Vlog, Recipe) that pre-fill platforms, YouTube format, tone and a context hint.

## Tech stack

| Layer | Choice |
|---|---|
| Frontend | Next.js 14 (App Router) + TypeScript + Tailwind CSS; Vitest + Testing Library |
| Backend | Python 3.11+ · FastAPI · SQLAlchemy 2 · Alembic · Pydantic 2; pytest + ruff |
| Database | PostgreSQL (Supabase works) — SQLite by default for local development |
| Storage | Private local folder, or private S3-compatible bucket (AWS S3, Supabase Storage, R2, MinIO) |
| Video | FFmpeg / ffprobe |
| AI | OpenAI API behind service interfaces (transcription, vision, text) — or `mock` |
| Jobs | Redis + Celery in production; in-process thread pool by default locally |
| CI | GitHub Actions: ruff, pytest, migration compile, ESLint, tsc, Vitest, Next build, gitleaks |

---

## Prerequisites

| Tool | Version | Check |
|---|---|---|
| Python | 3.11 or newer (tested on 3.13) | `python --version` |
| Node.js | 20 or newer (tested on 24) | `node --version` |
| FFmpeg (with ffprobe) | any recent build | `ffmpeg -version` |
| Git | to clone the repo | `git --version` |

Install FFmpeg:

- **Windows:** `winget install Gyan.FFmpeg` (then open a new terminal)
- **macOS:** `brew install ffmpeg`
- **Ubuntu/Debian:** `sudo apt-get install ffmpeg`

Docker, PostgreSQL and Redis are **only** needed for the Docker Compose / production setup.

---

## Quick start (local, no API key)

This runs the full app with SQLite, local private storage, the in-process worker and the mock AI provider.

### 1. Backend (terminal 1)

**Windows (PowerShell):**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m scripts.seed_demo        # optional: demo@example.com / demo-password-123
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

**macOS / Linux:**

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m scripts.seed_demo                  # optional demo account
.venv/bin/uvicorn app.main:app --reload --port 8000
```

The database is created and migrated automatically on first start (`DB_AUTO_MIGRATE=true`) in `backend/data/`.
Check: <http://localhost:8000/api/v1/health> → `"database": "ok", "ffmpeg": "ok"`. API docs: <http://localhost:8000/docs>.

### 2. Frontend (terminal 2)

```bash
cd frontend
npm install
cp .env.example .env.local        # Windows: copy .env.example .env.local
npm run dev
```

Open <http://localhost:3000> and click **▶ Enter demo** — or type **any email/name and any password**. Locally the app runs in **demo login mode** (`DEMO_LOGIN` defaults to on when `APP_ENV=development`): accounts are created on first sign-in and the same name always opens the same workspace. Set `DEMO_LOGIN=false` to require real passwords; it is always off (and refused) when `APP_ENV=production`. Then click **New Generation**.

> Want a test video? On Windows, `powershell -ExecutionPolicy Bypass -File scripts/make_sample_video.ps1` creates `samples/sample-cooking-tip.mp4` (vertical, with on-screen text and a synthetic voice-over). On any OS you can use any short MP4.

---

## Turn on real AI analysis (OpenAI)

1. Create an API key on the OpenAI platform (billing must be enabled).
2. Create `backend/.env` (or `.env` in the repo root) from the template:

   ```bash
   cp .env.example backend/.env
   ```

3. Set:

   ```ini
   AI_PROVIDER=openai
   OPENAI_API_KEY=sk-...
   # optional overrides — use models your key can access
   OPENAI_TRANSCRIBE_MODEL=whisper-1
   OPENAI_VISION_MODEL=gpt-4.1-mini
   OPENAI_TEXT_MODEL=gpt-4.1-mini
   ```

4. Restart the backend. `GET /api/v1/health` now reports `"ai_provider": "openai"` and the yellow mock banner disappears.

If `AI_PROVIDER=openai` is set without a key, the backend refuses to start with a clear message. Model names are configuration, not code: if a model is retired or unavailable to your key, jobs fail with `ai_model_not_found` — change the variable and restart.

What gets sent to OpenAI per video: the extracted mono audio (for transcription), up to `FRAME_SAMPLE_COUNT` downscaled frames at low detail (one vision request), and the text brief (one request per selected platform, plus one per regeneration).

---

## Configuration

All backend settings are environment variables (or `.env`). The annotated template is [`.env.example`](.env.example). The most important:

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `development` | `production` enforces a non-default `JWT_SECRET` |
| `DATABASE_URL` | SQLite in `backend/data/app.db` | e.g. `postgresql+psycopg://user:pass@host:5432/db` |
| `JWT_SECRET` | dev value | **Set a long random value in production** |
| `AI_PROVIDER` | `mock` | `mock` or `openai` |
| `OPENAI_API_KEY` | — | Required when `AI_PROVIDER=openai` |
| `TASK_BACKEND` | `thread` | `thread` (local) or `celery` (production, needs `REDIS_URL`) |
| `STORAGE_BACKEND` | `local` | `local` (`STORAGE_DIR`) or `s3` (`S3_*` variables) |
| `MAX_UPLOAD_MB` / `MAX_DURATION_SECONDS` | `500` / `900` | Upload limits |
| `FRAME_SAMPLE_COUNT` | `8` | Frames sent to the vision model (cost/latency control) |
| `DAILY_JOB_QUOTA` | `30` | AI jobs per user per 24 h (`0` = unlimited) |
| `RATE_LIMIT_*` | see template | Per-user/IP request limits |
| `CORS_ORIGINS` | `http://localhost:3000,…` | Comma-separated frontend origins |

Frontend: `frontend/.env.local` → `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` (the only frontend setting; never put secrets in `NEXT_PUBLIC_*`).

---

## Tests, lint, type-check and build

```bash
# Backend (from backend/, with the venv active or using .venv paths)
ruff check .
pytest                       # 38 tests: auth, stats, upload validation, pipeline, authorization, schemas, edit/regenerate, export, deletion, quotas
alembic upgrade head         # apply migrations manually (normally automatic)

# Frontend (from frontend/)
npm run lint
npm run typecheck
npm test                     # 23 tests: formatting/copy helpers, templates, API client, CopyButton, FieldEditor, status components
npm run build
```

Backend tests generate small videos with FFmpeg; they are skipped automatically if FFmpeg is missing. CI (`.github/workflows/ci.yml`) runs all of the above plus a PostgreSQL migration compile and a gitleaks secret scan.

Regenerate the guide screenshots (drives the real UI with Playwright):

```bash
pip install playwright        # in any Python environment
python scripts/capture_guide_screenshots.py --channel msedge   # or: playwright install chromium; omit --channel
```

---

## Run with Docker Compose (PostgreSQL + Redis + Celery)

```bash
cp .env.example .env          # set JWT_SECRET; optionally AI_PROVIDER=openai + OPENAI_API_KEY
docker compose up --build
```

- App: <http://localhost:3000> · API: <http://localhost:8000/docs>
- Services: `postgres`, `redis`, `api` (runs migrations on start), `worker` (Celery), `frontend`.
- The API and worker share the `media` volume for local storage. With `STORAGE_BACKEND=s3` the volume is not needed.

---

## Production deployment

**Frontend → Vercel**

1. Import the repository, set **Root Directory** to `frontend`.
2. Environment variable: `NEXT_PUBLIC_API_BASE_URL=https://api.your-domain.com`.
3. Deploy.

**API + worker → any container host with FFmpeg** (Render, Railway, Fly.io, ECS, a VM)

1. Build `backend/Dockerfile` (it installs FFmpeg).
2. Run two processes from the same image:
   - API: `uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers`
   - Worker: `celery -A app.workers.celery_app worker --loglevel=INFO --concurrency=2`
3. Set on **both**: `APP_ENV=production`, `JWT_SECRET`, `DATABASE_URL`, `REDIS_URL`, `TASK_BACKEND=celery`, `STORAGE_BACKEND=s3` + `S3_*`, `AI_PROVIDER`/`OPENAI_API_KEY`, `CORS_ORIGINS=https://your-frontend.vercel.app`.
4. Migrations: run `alembic upgrade head` as a release step and set `DB_AUTO_MIGRATE=false` on the worker (or leave it on for a single API instance).
5. Put the API behind HTTPS and make sure the proxy allows request bodies up to `MAX_UPLOAD_MB`.

**Supabase**

- Database: use the project's Postgres connection string as `DATABASE_URL` (`postgresql+psycopg://…`). Alembic creates the tables; `backend/migrations/schema.postgres.sql` contains the same DDL if you prefer the SQL editor.
- Storage: create a **private** bucket, enable the S3 protocol, and set `S3_BUCKET`, `S3_ENDPOINT_URL` (`https://<project>.supabase.co/storage/v1/s3`), `S3_REGION`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`.
- Auth: this MVP uses its own email/password accounts, not Supabase Auth.

**Secrets:** keep them in the host's secret manager. `.env` files are git-ignored; `.env.example` contains placeholders only.

---

## Branding and theme

- The UI shows the name **AutoContent** with the tagline *Automate. Create. Grow.* Change both in `frontend/lib/brand.ts` (and the browser-tab title in `frontend/app/layout.tsx`).
- Colours live in `frontend/tailwind.config.ts` (`ink` = dark surfaces, `brand` = violet) and the shared button/card/input styles in `frontend/app/globals.css`.
- Templates are defined in `frontend/lib/templates.ts` — add or edit presets there.
- The illustration is original artwork (`components/HeroArt.tsx`); no third-party platform logos are used.

---

## Operating the app

Step-by-step instructions with annotated screenshots are in the **[User Guide](docs/USER_GUIDE.md)**. In short:

1. **New generation** → drop a video → (optional) topic, audience, language, tone, notes → tick platforms (+ YouTube Shorts / Long-form) → **Upload & start analysis**.
2. Watch the status steps. On **Failed**, read the message and click **Retry** (add a topic if asked).
3. Read **Video analysis** (transcript, visual summary, sampled frames, limitations).
4. In **Platform drafts**, switch tabs, edit fields, **Save changes**; **Copy** a field or **Copy all**; **↻ Regenerate** a field or the platform; **Export .md / .json**.
5. **History** → search, **Open** or **Delete** (permanent).

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| Frontend says "Cannot reach the server" | Backend not running, wrong `NEXT_PUBLIC_API_BASE_URL`, or the frontend origin is missing from `CORS_ORIGINS`. |
| Health shows `"ffmpeg": "missing"` | Install FFmpeg and restart; or set `FFMPEG_PATH` / `FFPROBE_PATH` to the executables. |
| Backend exits: "AI_PROVIDER=openai requires OPENAI_API_KEY" | Add the key or switch back to `AI_PROVIDER=mock`. |
| Backend exits: "JWT_SECRET must be set…" | You set `APP_ENV=production`; provide a strong `JWT_SECRET`. |
| Jobs stay **Queued** | `TASK_BACKEND=celery` without a running worker or Redis. Start the worker, or use `thread` locally. |
| Job failed `interrupted` | The API restarted during a thread-mode job. Click **Retry**. |
| Job failed `ai_auth_failed` / `ai_model_not_found` / `ai_rate_limited` | Check the key, the `OPENAI_*_MODEL` names, and your OpenAI quota/billing. |
| Upload returns 413 behind a proxy | Raise the proxy's body size limit (e.g. nginx `client_max_body_size`). |
| `npm` blocked in PowerShell ("running scripts is disabled") | Use `npm.cmd …`, or `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. |
| Port 3000/8000 in use | `npm run dev -- -p 3001` / `uvicorn … --port 8001`, and update `NEXT_PUBLIC_API_BASE_URL` / `CORS_ORIGINS`. |
| Reset local data | Stop the backend and delete `backend/data/` (database + uploaded files). |

Logs are JSON lines on stdout (`LOG_LEVEL`). They include job/video IDs and stages, never transcripts, captions, keys or media.

---

## Project structure

```text
social-media-ai-generator/
├── README.md                     ← you are here
├── .env.example                  ← backend configuration template (placeholders only)
├── .gitignore
├── docker-compose.yml            ← postgres + redis + api + worker + frontend
├── .github/workflows/ci.yml      ← lint, tests, type-check, build, secret scan
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt / requirements-dev.txt / pyproject.toml
│   ├── alembic.ini
│   ├── migrations/
│   │   ├── env.py
│   │   ├── versions/0001_initial_schema.py
│   │   └── schema.postgres.sql   ← generated PostgreSQL DDL (reference)
│   ├── app/
│   │   ├── main.py               ← FastAPI app, CORS, lifespan (migrations, job recovery)
│   │   ├── db.py                 ← engine/session (PostgreSQL or SQLite)
│   │   ├── core/                 ← config, security (JWT/PBKDF2), errors, logging, rate limiting
│   │   ├── models/entities.py    ← users, user_settings, videos, video_analyses, generation_jobs, generated_content
│   │   ├── schemas/              ← api.py (request/response), content.py (per-platform output schemas)
│   │   ├── api/                  ← auth, videos (upload/analyze/generate/results/export/media/delete), jobs, results, history, settings, meta
│   │   ├── services/             ← video_processor, transcription, visual_analysis, content_brief,
│   │   │                           platform_generator, pipeline, storage, exporter, ai_client
│   │   └── workers/              ← celery_app.py, runner.py (celery | thread | sync)
│   ├── scripts/seed_demo.py
│   └── tests/                    ← 38 pytest tests
├── frontend/
│   ├── Dockerfile
│   ├── app/                      ← login, register, dashboard, upload, templates, generations/[id], history, settings
│   ├── components/               ← AppShell (sidebar + top bar), Icons, Sparkline, HeroArt, ResultCard, FieldEditor, CopyButton, ProcessingStatus,
│   │                               AnalysisPanel, PlatformPicker, StatusBadge, AuthedImage, AuthForm
│   ├── lib/                      ← api client (incl. XHR upload progress), auth, types, formatting
│   └── tests/                    ← 23 Vitest tests
├── docs/
│   ├── USER_GUIDE.md
│   ├── ARCHITECTURE.md
│   ├── API.md
│   ├── IMAGES/                   ← diagrams (SVG), annotated screenshots (SVG), raw screenshots (PNG)
│   └── spec/                     ← the original product specification
├── scripts/
│   ├── make_sample_video.ps1     ← builds samples/sample-cooking-tip.mp4 (Windows)
│   └── capture_guide_screenshots.py
└── samples/sample-cooking-tip.mp4
```

---

## What needs external keys or setup

| Capability | Works out of the box? | Needs |
|---|---|---|
| Accounts, upload, validation, FFmpeg processing, frames, thumbnails, states, editing, copy, export, history, deletion, rate limits | ✅ Yes (tested) | FFmpeg installed |
| Speech transcription | ❌ Reported as "not performed" | `AI_PROVIDER=openai` + `OPENAI_API_KEY` |
| Visual frame analysis | ❌ Reported as "not performed" | same |
| AI-written platform copy | ⚠️ Mock templates from your topic, clearly labelled | same |
| PostgreSQL | SQLite used instead | `DATABASE_URL` (Docker Compose provides one) |
| Redis + Celery worker | In-process thread pool used instead | `REDIS_URL`, `TASK_BACKEND=celery`, a running worker |
| Cloud storage (S3 / Supabase) | Local private folder used instead | `STORAGE_BACKEND=s3` + `S3_*` |

**Verification status of this delivery:** the mock-mode path, SQLite, local storage and thread worker were run end-to-end (automated tests + manual browser run + the screenshot script). The OpenAI integration, PostgreSQL, Redis/Celery, S3 and the Docker images were implemented but **not executed** in the build environment (no API key, Docker, Postgres or Redis available there). The PostgreSQL migration was compiled to SQL successfully.

## Known limitations and follow-ups

- **OpenAI path untested here** — run one real video after adding a key; adjust model names if your account lacks the defaults.
- Long videos: transcription audio must stay under the provider's upload limit (~25 MB ≈ 100+ min at 32 kbps); the default 15-minute cap keeps well within it. No chunking is implemented.
- In `thread` mode jobs do not survive a restart (they are marked failed/recoverable). Use Celery in production.
- Rate limiting is in-memory per API instance; use Redis-backed limits with multiple replicas.
- JWT is stored in `localStorage`; consider HttpOnly cookies for stricter deployments.
- No email verification / password reset, no malware scanning, no automatic retention expiry.
- Mock-mode drafts are English templates; real language handling needs the OpenAI provider.
- Out of scope by design: publishing, scheduling, social OAuth, analytics, teams, billing.
