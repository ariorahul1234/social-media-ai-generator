# Architecture

## 1. High-level components

```mermaid
flowchart TD
    U[User] --> FE[Next.js Web App]
    FE --> API[FastAPI Backend]
    API --> DB[(PostgreSQL)]
    API --> STORE[(Private Object Storage)]
    API --> Q[Background Job Queue]
    Q --> W[Video Worker]
    W --> FF[FFmpeg: audio + sampled frames]
    FF --> STT[Speech Transcription Service]
    FF --> VA[Visual Analysis Service]
    STT --> CA[Content Brief Builder]
    VA --> CA
    CA --> GEN[Platform Content Generator]
    GEN --> DB
    FE --> API
    FE --> OUT[Editable Results + Copy]
```

## 2. Suggested repository layout

```text
social-media-ai-generator/
├── README.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── frontend/
│   ├── app/
│   │   ├── dashboard/
│   │   ├── upload/
│   │   ├── generations/[id]/
│   │   ├── history/
│   │   └── settings/
│   ├── components/
│   ├── lib/
│   └── tests/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── video_processor.py
│   │   │   ├── transcription.py
│   │   │   ├── visual_analysis.py
│   │   │   ├── content_brief.py
│   │   │   └── platform_generator.py
│   │   └── workers/
│   ├── migrations/
│   └── tests/
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API.md
│   ├── USER_GUIDE.md
│   └── IMAGES/
└── .github/workflows/ci.yml
```

## 3. Processing pipeline

1. **Upload:** validate media and store it in private object storage.
2. **Queue:** create a generation job and return its identifier.
3. **Preprocess:** inspect metadata, extract audio, sample frames, create a thumbnail.
4. **Transcribe:** transcribe speech when audio exists.
5. **Analyze visuals:** send a bounded, representative set of frames to the multimodal analysis service.
6. **Build content brief:** combine transcript, visual observations, metadata, and optional user context.
7. **Generate:** validate structured output against platform-specific schemas.
8. **Persist:** save analysis, generated platform content, and job status.
9. **Review:** frontend loads editable content with copy controls.

Do not send every frame to the vision model. Use configurable sampling and file/duration limits to control cost and latency. Respect provider payload and model constraints.

## 4. Suggested API contract

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/videos` | Create upload / upload video |
| GET | `/api/v1/videos/{video_id}` | Get video metadata and state |
| POST | `/api/v1/videos/{video_id}/analyze` | Queue analysis |
| GET | `/api/v1/jobs/{job_id}` | Get job status |
| POST | `/api/v1/videos/{video_id}/generate` | Generate selected platform outputs |
| GET | `/api/v1/videos/{video_id}/results` | Get generated results |
| PATCH | `/api/v1/results/{result_id}` | Edit generated fields |
| POST | `/api/v1/results/{result_id}/regenerate` | Regenerate a platform or field |
| GET | `/api/v1/history` | List user's generations |
| DELETE | `/api/v1/videos/{video_id}` | Delete video and associated data |

Use consistent response schemas, validation errors, pagination, and authorization. The exact upload strategy (multipart or signed upload URL) should be selected based on the chosen storage provider and documented.

## 5. Data model

Suggested entities:

- `users`: account identity and settings.
- `videos`: owner, storage key, filename, MIME type, size, duration, status, created timestamp.
- `video_analyses`: transcript, visual summary, detected language, structured content brief, analysis warnings.
- `generation_jobs`: job type, state, progress, error code/message, timestamps.
- `generated_content`: video ID, platform, format, structured output JSON, edited output JSON, version, timestamps.
- `user_settings`: default language, tone, audience, preferences.

Use foreign keys, indexes, timestamps, and user ownership constraints. Store large media in object storage, not in PostgreSQL.

## 6. Content output schema

Use typed schemas and validate model output. Example shape:

```json
{
  "platform": "instagram",
  "format": "reels",
  "hook": "A short opening hook",
  "title": null,
  "description": "A platform-appropriate caption",
  "keywords": ["keyword one", "keyword two"],
  "hashtags": ["#RelevantTag", "#AnotherTag"],
  "call_to_action": "Tell viewers what to do next",
  "thumbnail_text": "Optional cover text",
  "notes": []
}
```

Fields may be optional by platform. Do not force irrelevant fields into every platform's result.

## 7. Reliability and security

- Keep provider credentials server-side.
- Use private storage and short-lived signed URLs where appropriate.
- Enforce upload limits, MIME inspection, and media probing.
- Consider malware scanning appropriate to the deployment environment.
- Authorize every video, job, and result lookup by owner.
- Apply rate limits and per-user usage quotas.
- Avoid logging transcripts, signed URLs, secrets, or raw media.
- Use bounded retries with backoff for transient provider errors.
- Make jobs idempotent where practical.
- Delete temporary files after processing.
- Delete stored video and derived data when the user requests deletion.
- Document retention behavior.
