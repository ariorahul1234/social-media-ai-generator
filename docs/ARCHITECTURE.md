# Architecture

![Architecture diagram](IMAGES/architecture.svg)

```mermaid
flowchart LR
    U[User browser<br/>Next.js app] -->|JWT + JSON / multipart| API[FastAPI /api/v1]
    API --> DB[(PostgreSQL<br/>SQLite in dev)]
    API --> ST[(Private storage<br/>local dir or S3)]
    API -->|enqueue job id| Q[Redis / Celery<br/>or in-process thread]
    Q --> W[Worker: pipeline.run_job]
    W --> FF[FFmpeg / ffprobe]
    W --> TR[Transcriber]
    W --> VA[Visual analyzer]
    W --> CB[Content brief]
    CB --> GEN[Platform generator]
    TR & VA & GEN -.->|AI_PROVIDER=openai| OAI[OpenAI API]
    W --> DB
    W --> ST
```

## Components

| Component | Location | Responsibility |
|---|---|---|
| Web app | `frontend/` (Next.js 14 App Router, TypeScript, Tailwind) | Auth screens, upload with progress (XHR), status polling, analysis view, editable result cards, copy/export, history, settings. Client-rendered; talks only to the API. |
| API | `backend/app/main.py`, `backend/app/api/*` | Auth (JWT, PBKDF2 passwords), upload validation, ownership checks, rate limits/quotas, job creation, edits/regeneration, export, deletion, health. |
| Job runner | `backend/app/workers/runner.py`, `celery_app.py` | Dispatches `run_job(job_id)` to Celery (`TASK_BACKEND=celery`), a local thread pool (`thread`, default) or inline (`sync`, tests). |
| Pipeline | `backend/app/services/pipeline.py` | Orchestrates one job in its own DB session and temp dir. Stages: `preprocessing → sampling_frames → transcribing → analyzing_visuals → building_brief → analyzed → generating → done`. |
| Video processing | `services/video_processor.py` | `ffprobe` metadata (incl. rotation), validation, mono 16 kHz MP3 extraction, N evenly spaced JPEG frames scaled to ≤ `FRAME_MAX_WIDTH`. |
| Transcription | `services/transcription.py` | `Transcriber` interface; `OpenAITranscriber` / `MockTranscriber`. Statuses: `completed, no_audio, no_speech, unavailable, failed`. |
| Visual analysis | `services/visual_analysis.py` | `VisualAnalyzer` interface; sends ≤ N low-detail frames in one request; output validated with Pydantic. |
| Content brief | `services/content_brief.py` | Merges evidence + user context, records `evidence_level` and warnings (missing modalities, truncation, topic conflict). |
| Generator | `services/platform_generator.py` | `ContentGenerator` interface; one prompt + JSON schema per target; validation → one repair round-trip → trim-to-fit fallback. Mock generator builds labelled templates. |
| Schemas | `schemas/content.py` | Per-platform Pydantic models, normalisation (hashtags, lists), field specs for the UI, `force_fit`. |
| Storage | `services/storage.py` | `LocalStorage` (path-traversal-safe) and `S3Storage` (S3/Supabase/R2/MinIO). Keys: `users/{owner}/videos/{video}/{source.ext, thumbnail.jpg, frames/frame_NN.jpg}`. |

## Data model

```mermaid
erDiagram
    users ||--o| user_settings : has
    users ||--o{ videos : owns
    users ||--o{ generation_jobs : owns
    videos ||--o| video_analyses : has
    videos ||--o{ generation_jobs : has
    videos ||--o{ generated_content : has
    users {
        string id PK
        string email UK
        string password_hash
        datetime created_at
    }
    user_settings {
        string user_id PK,FK
        string default_language
        string default_tone
        string default_audience
        json default_platforms
        json default_youtube_formats
    }
    videos {
        string id PK
        string owner_id FK
        string storage_key
        string thumbnail_key
        string original_filename
        string mime_type
        bigint size_bytes
        float duration_seconds
        int width
        int height
        bool has_audio
        string status
        string topic
        string audience
        string language
        string tone
        text context
        json platforms
        json youtube_formats
        datetime created_at
    }
    video_analyses {
        string id PK
        string video_id FK,UK
        text transcript
        string transcript_status
        string transcript_language
        string visual_status
        text visual_summary
        json visual_observations
        json on_screen_text
        json frames
        json media_info
        json content_brief
        json warnings
        string provider
    }
    generation_jobs {
        string id PK
        string video_id FK
        string owner_id FK
        string job_type
        string state
        string stage
        int progress
        json payload
        json warnings
        string error_code
        text error_message
        bool recoverable
        datetime created_at
    }
    generated_content {
        string id PK
        string video_id FK
        string platform
        string format
        json output
        json edited_output
        int version
        string provider
    }
```

- Migrations: Alembic (`backend/migrations/versions/0001_initial_schema.py`), portable across SQLite and PostgreSQL. `backend/migrations/schema.postgres.sql` is the generated PostgreSQL DDL for reference / Supabase SQL editor.
- `generated_content` has `UNIQUE(video_id, platform, format)`; `edited_output` is `NULL` until the user saves edits, so the AI original is always kept.
- Foreign keys cascade on delete; the API also removes the storage prefix.
- Large media is never stored in the database.

## Key decisions (and why)

| Decision | Reason |
|---|---|
| **Background jobs: Celery + Redis in production, in-process thread pool by default** | Celery is the spec's preference; the thread fallback means the app runs locally with no Redis. Thread mode is single-instance only; unfinished jobs are marked `failed/interrupted` (recoverable) at startup. `run_job` is idempotent (finished jobs are skipped) and Celery uses `acks_late`. |
| **Multipart upload through the API** (not presigned URLs) | Works identically for local and S3 storage and lets the API validate magic bytes and `ffprobe` before anything is accepted. For very large files behind a size-limited proxy, switch to presigned uploads (documented as a follow-up). |
| **SQLite default, PostgreSQL in production** | Zero-setup local runs; same Alembic migration for both. |
| **Mock provider when no key** | Lets the full UI/flow be tested without credentials, while being explicit that no analysis was done — the mock never invents transcript or visual observations. |
| **Analysis + generation in one job** | One click for the user; `generate` jobs and synchronous single-call regeneration reuse the saved brief so video processing never repeats. |
| **Owner checks return 404** | Avoids leaking the existence of other users' resources. |
| **JWT in `localStorage`** | Simple for an MVP with a separate API origin. For stricter deployments, move to an HttpOnly cookie on a shared parent domain (follow-up). |

## Reliability & security

- Provider credentials only on API/worker hosts; the browser receives a JWT only.
- Upload checks: extension allow-list, declared MIME, magic bytes, streamed size cap, `ffprobe` video stream + duration bounds.
- Private storage only; media served through owner-checked endpoints with `Cache-Control: private`.
- In-memory sliding-window rate limits (auth, uploads, AI calls) + per-user 24 h job quota stored in the DB. With several API replicas, move the limiter to Redis.
- OpenAI SDK with bounded retries (`OPENAI_MAX_RETRIES`, exponential backoff) and timeouts; provider errors mapped to safe messages.
- JSON-lines logs contain IDs, stages and exception *types* — never transcripts, captions, keys or media.
- Temp directories removed after every upload and job (`finally:` blocks).
- `APP_ENV=production` refuses to start with the default JWT secret.
- Malware scanning is not included; if users can upload untrusted files in your deployment, add a scanner (e.g. ClamAV) before `ffprobe`.

## Retention

Data is retained until the owner deletes it. Deleting a video removes the storage prefix (video, frames, thumbnail) and all DB rows. There is no automatic expiry in the MVP; add a scheduled cleanup if your policy requires one.
