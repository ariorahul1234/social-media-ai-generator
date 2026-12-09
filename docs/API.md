# API Reference

Base URL: `http://localhost:8000` (local). All application endpoints live under **`/api/v1`**.
Interactive OpenAPI docs are served by the running backend at **`/docs`** (Swagger UI) and **`/redoc`**.

- **Auth:** `Authorization: Bearer <access_token>` on every endpoint except `health`, `platforms`, `auth/register` and `auth/login`.
- **Ownership:** every video, job and result is checked against the caller. Another user's IDs return **404** (not 403) so their existence is not revealed.
- **Content type:** JSON, except the upload (`multipart/form-data`) and media/export downloads.
- **No publishing endpoints exist.** The API never contacts social platforms.

## Error format

Every error has the same envelope:

```json
{ "error": { "code": "file_too_large", "message": "The file is larger than the 500 MB limit.", "details": null } }
```

| HTTP | Typical `code` values |
|---|---|
| 400 | `empty_file` |
| 401 | `unauthorized`, `invalid_credentials` |
| 404 | `not_found` |
| 409 | `email_taken`, `job_in_progress`, `not_analyzed` |
| 413 | `file_too_large` |
| 415 | `unsupported_file_type`, `invalid_media` (magic bytes) |
| 422 | `validation_error` (with `details[]`), `invalid_media`, `no_video_stream`, `too_short`, `too_long`, `insufficient_evidence`, `field_not_regenerable` |
| 429 | `rate_limited` (with `details.retry_after_seconds`), `quota_exceeded` |
| 500 | `internal_error`, `ffmpeg_missing` |
| 502 | AI provider failures during synchronous regeneration: `ai_timeout`, `ai_rate_limited`, `ai_auth_failed`, `ai_model_not_found`, `invalid_ai_output`, … |

---

## Meta

### `GET /api/v1/health` (also `GET /health`)
No auth. Returns status of the database and FFmpeg, provider mode and limits — never secrets.

```json
{ "status": "ok", "version": "1.0.0", "database": "ok", "ffmpeg": "ok", "ai_provider": "mock",
  "task_backend": "thread", "storage_backend": "local",
  "limits": { "max_upload_mb": 500, "max_duration_seconds": 900, "allowed_extensions": [".avi", ".m4v", ".mkv", ".mov", ".mp4", ".webm"] } }
```

### `GET /api/v1/platforms`
No auth. The supported targets and their editable fields (the UI renders editors from this).

```json
[{ "key": "instagram:reels", "platform": "instagram", "format": "reels", "label": "Instagram Reels",
   "fields": [{ "name": "hook", "label": "Opening hook", "kind": "text", "required": true, "max_length": 150, "max_items": null, "help": "…" }, …] }, …]
```

Targets: `youtube:shorts`, `youtube:long_form`, `instagram:reels`, `tiktok:video`, `facebook:reels`.

---

## Auth

| Method | Path | Body | Response |
|---|---|---|---|
| POST | `/api/v1/auth/register` | `{ "email", "password" (8–128 chars) }` | `201 TokenOut` |
| POST | `/api/v1/auth/login` | `{ "email", "password" }` | `200 TokenOut` |
| GET | `/api/v1/auth/me` | — | `User` |

`TokenOut = { "access_token": "<JWT>", "token_type": "bearer", "user": { "id", "email", "created_at" } }`. Tokens expire after `JWT_EXPIRES_MINUTES` (default 7 days). Rate-limited per IP (`RATE_LIMIT_AUTH_PER_MINUTE`).

---

## Videos

### `POST /api/v1/videos` — upload
`multipart/form-data`. Upload strategy: **multipart through the API** (simple, works with local and S3 storage; the API streams to a temp file, validates, then writes to private storage).

| Field | Required | Notes |
|---|---|---|
| `file` | yes | `.mp4 .mov .m4v .webm .mkv .avi` by default |
| `topic` | no | ≤ 300 chars |
| `audience` | no | ≤ 300 chars |
| `language` | no | default `auto` (match the video) |
| `tone` | no | ≤ 60 chars |
| `context` | no | ≤ 2000 chars |
| `platforms` | no | comma list or JSON array of `youtube, instagram, tiktok, facebook` (default: all) |
| `youtube_formats` | no | `shorts`, `long_form` (default `shorts`) |

Validation order: size header → extension → declared MIME → magic bytes → streamed size limit → `ffprobe` (has a video stream, duration within limits). Returns **`201 Video`** with `status: "uploaded"`. Rate-limited (`RATE_LIMIT_UPLOADS_PER_HOUR`).

```bash
curl -H "Authorization: Bearer $TOKEN" -F file=@clip.mp4 -F topic="Pasta tips" \
     -F platforms=youtube,tiktok -F youtube_formats=shorts,long_form http://localhost:8000/api/v1/videos
```

### `GET /api/v1/videos/{video_id}`
Returns `Video`:

```json
{ "id": "…", "original_filename": "clip.mp4", "mime_type": "video/mp4", "size_bytes": 223829,
  "duration_seconds": 21.58, "width": 720, "height": 1280, "has_audio": true,
  "status": "completed", "has_thumbnail": true,
  "options": { "topic": "…", "audience": null, "language": "auto", "tone": "friendly", "context": null,
               "platforms": ["youtube","tiktok"], "youtube_formats": ["shorts"] },
  "created_at": "…", "updated_at": "…",
  "latest_job": { …Job… },
  "analysis": { "transcript_status": "completed|no_audio|no_speech|unavailable|failed", "transcript": "…|null",
                "transcript_language": "english", "visual_status": "completed|no_frames|unavailable|failed",
                "visual_summary": "…|null", "visual_observations": [{ "frame": 0, "timestamp": 1.3, "description": "…" }],
                "on_screen_text": ["…"], "frames": [{ "index": 0, "timestamp": 1.3 }],
                "media_info": { "orientation": "vertical", … }, "content_brief": { "evidence_level": "video|user_context_only|none", … },
                "warnings": ["…"], "provider": "openai|mock", "updated_at": "…" } }
```

Video `status`: `uploaded → queued → processing → analyzed → generating → completed`, or `failed`.

### `POST /api/v1/videos/{video_id}/analyze` — queue analysis (+ generation)
Body (optional): `{ "options": GenerationOptions }` to update the topic/platforms before (re)trying.
Returns **`202 Job`**. Runs: preprocess → transcribe → analyse frames → build brief → generate drafts for the video's platforms. Also the **retry** endpoint for failed jobs. `409 job_in_progress` if a job is already queued/processing. Counts toward the daily quota.

### `POST /api/v1/videos/{video_id}/generate` — generate platforms from the saved analysis
Body: `{ "platforms": ["youtube"], "youtube_formats": ["long_form"] }`. Returns **`202 Job`**. Requires a saved analysis (`409 not_analyzed`). Existing drafts for platforms not listed are untouched; listed ones are regenerated (edits cleared, version +1).

### `GET /api/v1/videos/{video_id}/results`
`Result[]` in platform order.

### `GET /api/v1/videos/{video_id}/export?format=markdown|json`
File download (`Content-Disposition: attachment`) of the current (edited where applicable) content.

### `GET /api/v1/videos/{video_id}/thumbnail` · `GET /api/v1/videos/{video_id}/frames/{index}`
`image/jpeg` for the owner only (`Cache-Control: private`). The frontend fetches these with the bearer token and displays blob URLs — media is never public.

### `DELETE /api/v1/videos/{video_id}`
**204**. Permanently deletes the stored video, frames, thumbnail, analysis, jobs and results. `409` while a job is processing.

---

## Jobs

### `GET /api/v1/jobs/{job_id}`

```json
{ "id": "…", "video_id": "…", "job_type": "analyze|generate|regenerate", "state": "queued|processing|completed|failed",
  "stage": "queued|preprocessing|sampling_frames|transcribing|analyzing_visuals|building_brief|analyzed|generating|done",
  "progress": 0-100, "targets": ["tiktok:video"], "warnings": [], "error_code": null, "error_message": null,
  "recoverable": true, "created_at": "…", "started_at": "…", "finished_at": "…" }
```

The frontend polls `GET /videos/{id}` (which embeds `latest_job`) every 2 s while a job is active.

---

## Results

`Result`:

```json
{ "id": "…", "video_id": "…", "target": "tiktok:video", "platform": "tiktok", "format": "video", "label": "TikTok",
  "content": { …current fields (edited if edited)… }, "original": { …last generated fields… },
  "is_edited": false, "version": 1, "provider": "openai|mock", "created_at": "…", "updated_at": "…" }
```

Field sets per target:

| Target | Fields |
|---|---|
| `youtube:shorts`, `youtube:long_form` | `title`*, `hook`, `description`*, `primary_keywords`, `secondary_keywords`, `tags` (≤500 chars total), `hashtags`, `call_to_action`, `pinned_comment`, `thumbnail_text`, `notes` |
| `instagram:reels` | `hook`*, `caption`*, `hashtags` (≤30), `call_to_action`*, `cover_text`, `notes` |
| `tiktok:video` | `hook`*, `caption`*, `hashtags` (≤10), `keywords`, `call_to_action`*, `cover_text`, `notes` |
| `facebook:reels` | `title`*, `caption`*, `hashtags` (≤10), `call_to_action`*, `notes` |

`*` required. Exact limits come from `GET /platforms`. Hashtags are normalised (`#` added, spaces/punctuation removed, de-duplicated).

### `PATCH /api/v1/results/{result_id}` — save edits
Body: `{ "fields": { "caption": "New caption", "hashtags": ["pasta", "#Cooking"] } }`. Merged with current content and validated against the schema. `422 validation_error` with `details: [{ "field", "message" }]`. Version +1.

### `POST /api/v1/results/{result_id}/revert`
Discards saved edits (back to `original`).

### `POST /api/v1/results/{result_id}/regenerate`
Body: `{ "field": "hook" | null, "instructions": "optional, ≤500 chars" }`.
- `field: null` → regenerate the whole platform draft (edits for this platform are replaced).
- `field: "<name>"` → regenerate only that field; every other field (including saved edits) is kept.

Synchronous (one model call). Counts toward the daily quota and the hourly AI rate limit. `notes` cannot be regenerated.

---

## History, settings, usage

| Method | Path | Notes |
|---|---|---|
| GET | `/api/v1/history?page=1&page_size=20&q=` | `{ items: HistoryItem[], page, page_size, total }`, newest first; `q` filters filename/topic |
| GET | `/api/v1/settings` | `{ default_language, default_tone, default_audience, default_platforms, default_youtube_formats }` |
| PUT | `/api/v1/settings` | same shape |
| GET | `/api/v1/usage` | `{ jobs_last_24h, daily_job_quota, max_upload_mb, max_duration_seconds, ai_provider }` |

### `GET /api/v1/stats?days=14`
Dashboard numbers for the caller, computed only from this app's data (`days` 7–60):

```json
{ "total_videos": 2, "completed_videos": 1, "failed_videos": 1, "success_rate": 50,
  "total_drafts": 5, "edited_drafts": 1, "jobs_last_24h": 3, "daily_job_quota": 30,
  "days": ["2026-11-26", …], "videos_per_day": [0, …, 2], "drafts_per_day": [0, …, 5], "jobs_per_day": [0, …, 3],
  "activity": [{ "job_id": "…", "video_id": "…", "video_title": "…", "job_type": "analyze", "state": "completed",
                 "error_code": null, "target_count": 5, "field": null, "at": "…" }] }
```

`HistoryItem = { id, original_filename, status, topic, duration_seconds, targets[], result_count, has_thumbnail, created_at }`.
