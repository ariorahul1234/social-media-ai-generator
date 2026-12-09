# Claude Handoff — Social Media AI Generator

## Your task

Act as a senior full-stack engineer and product designer. Build a working MVP of the **Social Media AI Generator** from this specification.

The product lets a user upload a video, optionally add a topic/context, and receive editable, platform-specific social-media copy. It generates content only; it does **not** publish to social platforms or connect to social accounts.

Read these files before coding:

1. `docs/PRODUCT_SPECIFICATION.md`
2. `docs/ARCHITECTURE.md`
3. `docs/USER_GUIDE_REQUIREMENTS.md`
4. `docs/IMPLEMENTATION_PLAN.md`

## Required deliverables

Create a complete, runnable project with:

- All source code and configuration files.
- A comprehensive root `README.md` with prerequisites, setup, environment variables, local development, tests, deployment guidance, troubleshooting, and operating instructions.
- `.env.example` containing variable names and safe placeholder values only. Never put real secrets in source control.
- Database schema/migrations and seed/demo data where appropriate.
- Automated tests for important backend and frontend behavior.
- GitHub Actions CI workflow for linting and tests.
- `docs/USER_GUIDE.md` explaining how to operate the application.
- `docs/IMAGES/` containing original diagrams and operating-guide visuals (prefer Mermaid diagrams and locally generated SVG/PNG illustrations). Do not use fake screenshots or claim a screenshot depicts a working interface if it is only a mockup.
- A clear `docs/` architecture and API reference.

## Important engineering requirements

- Implement the full upload → processing → analysis → generation → review/copy workflow.
- The user may optionally enter topic, audience, language, tone, and context.
- Analyze actual video content. Use speech transcription and visual frame sampling. Clearly indicate if a capability is unavailable or has failed; never invent transcript or visual observations.
- Generate distinct outputs for YouTube (Shorts and long-form options), Instagram Reels, TikTok, and Facebook Reels.
- Generate titles/headlines where appropriate, descriptions/captions, hooks, keywords/tags, relevant hashtags, CTA suggestions, and thumbnail/cover text where appropriate.
- All generated content must be editable. Provide per-field copy and copy-all actions.
- Save generation history and allow users to view and delete their own videos/results.
- Do not implement automatic publishing, scheduling, OAuth to social platforms, or posting APIs in this MVP.
- Do not promise rankings, virality, views, or guaranteed SEO outcomes.
- Treat uploaded videos as private user data. Validate uploads, enforce configurable size/duration limits, use private storage, authorize every resource access, and clean up temporary files.
- Keep API keys on the server. Do not commit secrets. Include rate limiting, safe error handling, and reasonable AI usage limits.
- Use background jobs for long-running video processing. Show meaningful job states and recoverable errors.
- Avoid overengineering. Prefer a maintainable MVP with clear module boundaries.

## Technology preference

Use:
- Frontend: Next.js + TypeScript
- Styling: Tailwind CSS
- Backend: Python + FastAPI
- Database: PostgreSQL (Supabase is acceptable)
- Object storage: private Supabase Storage or S3-compatible storage
- Video processing: FFmpeg
- Speech transcription and multimodal analysis: OpenAI API, behind server-side service abstractions
- Background processing: Redis + Celery, or a clearly justified equivalent
- Deployment: Vercel for frontend and a suitable Python worker/API host

If a preferred service requires credentials or account setup, provide a local-development fallback or mock mode. Do not pretend external integrations work without credentials.

## Working method

1. Start by summarizing the implementation plan and any assumptions.
2. Create the complete project structure and implement the MVP, not just pseudocode.
3. Keep types, API contracts, database schema, and frontend behavior consistent.
4. Add tests and run available checks. Fix issues found.
5. Provide exact commands to install, configure, run, test, and build.
6. Finish with a file tree and a concise explanation of how to operate the app.
7. Clearly list any unfinished integrations or limitations.

If a requirement is ambiguous, choose a safe, conventional MVP default and document it rather than silently omitting it.
