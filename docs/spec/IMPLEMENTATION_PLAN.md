# Implementation Plan

## Milestone 1 — Foundation
- Initialize monorepo with frontend and backend.
- Add local development configuration and Docker Compose for PostgreSQL/Redis.
- Add environment validation and `.env.example`.
- Create database migrations and health endpoints.
- Create responsive dashboard shell.

**Done when:** frontend and backend start locally, database connects, health checks pass.

## Milestone 2 — Upload and media processing
- Build upload UI with progress and validation.
- Implement private object storage integration.
- Probe media metadata with FFmpeg/ffprobe.
- Extract audio and sample representative frames.
- Add background worker and job status polling.

**Done when:** valid video uploads and moves through visible processing states.

## Milestone 3 — AI analysis
- Add transcription service abstraction.
- Add visual analysis service abstraction.
- Build structured content brief.
- Save transcript, visual summary, warnings, and analysis state.
- Add mock provider mode for local development and tests.

**Done when:** analysis is evidence-based and missing modalities are reported honestly.

## Milestone 4 — Platform generation
- Add typed schemas for YouTube, Instagram, TikTok, and Facebook.
- Add separate prompt templates and generation services.
- Support YouTube Shorts and long-form formats.
- Add structured-output validation and safe retry/repair behavior.
- Add regeneration by platform or field.

**Done when:** each selected platform receives distinct, valid content.

## Milestone 5 — Review and history
- Build editable result cards/tabs.
- Add copy field and copy all controls.
- Add generation history and detail views.
- Add deletion of video and associated generated data.
- Add export to Markdown/JSON.

**Done when:** users can edit, copy, revisit, and delete their generated content.

## Milestone 6 — Quality and deployment
- Add backend and frontend tests.
- Add lint/type-check/test CI workflow.
- Add structured logging and operational health checks.
- Document deployment, migrations, storage, worker, and secrets.
- Run end-to-end tests on representative videos.

**Done when:** a clean environment can be configured and deployed using the documented steps.

## Priority order

P0: Upload, processing, transcription/visual analysis, platform generation, edit/copy.

P1: History, regeneration, export, deletion, robust error recovery.

P2: Authentication hardening, usage dashboard, advanced preferences, additional languages.

Do not add automatic publishing or social account integrations to this MVP.
