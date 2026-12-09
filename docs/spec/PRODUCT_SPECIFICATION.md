# Product Specification

## 1. Product summary

**Product name:** Social Media AI Generator

**Purpose:** A web application that turns an uploaded video into editable, platform-specific social media metadata and copy.

**Core promise:** Upload a video, optionally provide context, and receive useful draft content for multiple social platforms in one workspace.

**This is a content-generation tool only.** Users manually copy and publish the results. The MVP must not publish, schedule, or post content to social accounts.

## 2. Primary user journey

1. User signs in (if authentication is included in the chosen MVP deployment).
2. User opens the dashboard and selects **New generation**.
3. User uploads a supported video.
4. User may optionally provide:
   - Topic or subject
   - Target audience
   - Preferred output language
   - Tone/style
   - Additional context or campaign notes
5. User chooses platforms and video format.
6. User starts analysis.
7. The system validates and stores the video privately.
8. A background job extracts audio and samples frames.
9. Speech is transcribed and sampled frames are analyzed.
10. The system combines transcript, visual observations, and user-provided context into a structured content brief.
11. The generation engine creates platform-specific drafts.
12. User reviews and edits each field.
13. User copies individual fields or all content.
14. The generation is saved in history. User can revisit or delete it.

## 3. Supported platforms and output

### YouTube
Support both Shorts and long-form video formats:
- SEO-oriented title
- Description
- Primary and secondary keywords
- Tags
- Relevant hashtags
- Optional pinned-comment suggestion
- Optional thumbnail text

### Instagram Reels
- Opening hook
- Caption
- Relevant hashtags
- Call to action
- Optional cover text

### TikTok
- Short opening hook
- Caption
- Relevant hashtags
- Search-oriented keywords
- Call to action

### Facebook Reels
- Opening line or title
- Description/caption
- Relevant hashtags
- Call to action

Outputs must be tailored to each platform rather than duplicated across all platforms.

## 4. Analysis inputs

The system should combine:
- Audio transcript, when audio is present and transcription succeeds
- Visual frame observations, when frame extraction and image analysis succeed
- User-provided topic and context, if supplied
- User preferences such as language, audience, tone, and format

The video itself is the primary source. Optional user context helps disambiguate but must not override contradictory video evidence without a clear warning.

If audio is missing, transcription fails, or visual analysis is unavailable, show the limitation and continue only with the available evidence. Never fabricate observations.

## 5. Functional requirements

- Upload video with progress feedback.
- Validate file type, size, duration, and actual media content.
- Support configurable upload constraints.
- Show processing states: uploaded, queued, processing, analyzed, generating, completed, failed.
- Allow retry after recoverable failures.
- Show analysis summary and transcript where appropriate.
- Generate content for selected platforms.
- Edit generated fields inline.
- Copy each field and copy all content for a platform.
- Regenerate a platform or selected field without erasing other results.
- Save generation history.
- View and delete previous generations and associated media.
- Provide clear errors and usage feedback.

## 6. Non-functional requirements

- Secure private video storage.
- Server-side secret management.
- Authorization checks for every user-owned resource.
- Configurable rate limits and AI usage limits.
- Background processing for long-running tasks.
- Responsive and accessible UI.
- Structured logging without sensitive media contents or secrets.
- Reasonable timeouts, retries, and cleanup of temporary artifacts.
- Tests for core processing, API authorization, and content schema validation.

## 7. Out of scope for MVP

- Automatic publishing or scheduling.
- Social platform account connection or OAuth.
- Analytics ingestion from social platforms.
- Team collaboration and approval workflows.
- Billing/subscriptions.
- Mobile native applications.
- Guaranteed search rankings, reach, or engagement.

## 8. Acceptance criteria

The MVP is acceptable when a user can upload a video, optionally provide context, choose one or more platforms, receive content based on available audio/visual evidence, edit it, copy it, and revisit or delete the saved result. The application must clearly report failed or unavailable analysis steps and must not invent video details.
