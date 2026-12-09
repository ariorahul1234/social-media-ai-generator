# User Guide — Social Media AI Generator

This guide is for people who **use** the app. You do not need to be a developer. If someone else set the app up for you, skip to [chapter 4](#4-open-the-dashboard).

> **About the pictures.** Every screenshot here was captured from the running application (in local *mock mode*, which is why a yellow "Mock mode" banner appears at the top). The numbered red boxes were added afterwards to point things out. The three diagrams (workflow, architecture and processing states) are drawings, not screenshots.

---

## Contents

1. [What the app does — and does not do](#1-what-the-app-does--and-does-not-do)
2. [System requirements and API setup](#2-system-requirements-and-api-setup)
3. [Start the app on your computer](#3-start-the-app-on-your-computer)
4. [Open the dashboard](#4-open-the-dashboard)
5. [Upload a video](#5-upload-a-video)
6. [Add optional topic, audience, language, tone and context](#6-add-optional-topic-audience-language-tone-and-context)
7. [Choose platforms and YouTube format](#7-choose-platforms-and-youtube-format)
8. [Start the analysis and understand processing states](#8-start-the-analysis-and-understand-processing-states)
9. [Review the transcript and video analysis](#9-review-the-transcript-and-video-analysis)
10. [Review and edit platform results](#10-review-and-edit-platform-results)
11. [Copy one field or all platform content](#11-copy-one-field-or-all-platform-content)
12. [Regenerate a platform or a single field](#12-regenerate-a-platform-or-a-single-field)
13. [Find previous generations](#13-find-previous-generations)
14. [Delete a video and its data](#14-delete-a-video-and-its-data)
15. [Troubleshooting](#15-troubleshooting)
16. [Privacy, storage and API cost notes](#16-privacy-storage-and-api-cost-notes)

---

## 1. What the app does — and does not do

![Upload-to-results workflow: upload, optional context, choose platforms, validate and store, background processing with FFmpeg, transcription and frame analysis, content brief, draft generation, then review, copy and history](IMAGES/system-workflow.svg)

*Figure 1 — The whole journey from upload to copied drafts.*

**It does:**

- Take a video you upload and **listen to it** (speech-to-text) and **look at it** (a handful of sampled frames).
- Combine what it found with anything you tell it (topic, audience, tone…).
- Write **separate, editable drafts** for:
  - **YouTube** — Shorts and/or long-form: title, description, primary and secondary keywords, tags, hashtags, call to action, pinned-comment idea, thumbnail text.
  - **Instagram Reels** — hook, caption, hashtags, call to action, cover text.
  - **TikTok** — hook, caption, hashtags, search keywords, call to action.
  - **Facebook Reels** — opening line/title, caption, hashtags, call to action.
- Save everything so you can come back later, and delete it whenever you want.

**It does not:**

- Post, schedule or publish anything. It never connects to your social accounts. **You copy the text and post it yourself.**
- Promise views, rankings, reach or virality. The drafts are a starting point — always review them.
- Make things up. If it could not hear speech or analyse the visuals, it tells you so instead of guessing.

---

## 2. System requirements and API setup

| You need | Why |
|---|---|
| A modern browser (Chrome, Edge, Firefox, Safari) | To use the app |
| The app running somewhere (your computer or a server) | See chapter 3 |
| **FFmpeg** installed on the machine that runs the backend | To read videos, extract audio and sample frames |
| An **OpenAI API key** (optional but needed for real AI) | For transcription, visual analysis and copywriting |

### Mock mode vs. real AI mode

- **Mock mode** (default, no API key): uploads, processing, frames, editing, copying, history and deletion all work. But speech and visuals are **not analysed** — the app clearly says "Not performed (mock mode)" — and the drafts are simple templates built from your topic. Use it to try the app for free.
- **Real AI mode**: the person running the backend sets two values in the backend `.env` file:

  ```
  AI_PROVIDER=openai
  OPENAI_API_KEY=sk-...your key...
  ```

  then restarts the backend. The yellow "Mock mode" banner disappears.

To get a key: create an account at the OpenAI platform website, add billing, then create an API key under *API keys*. The key is a secret — it lives only in the backend's `.env` file and is never shown in the browser.

---

## 3. Start the app on your computer

The full technical instructions are in the [README](../README.md). The short version (Windows PowerShell; macOS/Linux commands are in the README):

1. **Start the backend** (first time: create the environment and install):

   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
   ```

   ✅ *Expected:* a line saying the API started. Opening <http://localhost:8000/api/v1/health> shows `"database": "ok"` and `"ffmpeg": "ok"`.

2. **Start the frontend** in a second terminal:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

   ✅ *Expected:* "Ready" and a local address, usually <http://localhost:3000>.

3. **Optional demo account:** `cd backend` then `.\.venv\Scripts\python.exe -m scripts.seed_demo` creates `demo@example.com` with password `demo-password-123` (local development only).

---

## 4. Open the dashboard

1. Open <http://localhost:3000> in your browser.
2. Sign in:
   - **Demo mode (default when running locally):** a green *Demo mode* box appears. Click **▶ Enter demo (no typing)**, or type **any** email or name (e.g. `aritra`) and **any** password, then **Sign in**. The same name always opens the same workspace.
   - **Normal mode** (`DEMO_LOGIN=false`, always in production): sign in with your account, or click **Create one** (email + a password of at least 8 characters).
3. You land on the **Dashboard**.

> Demo mode is for trying the app on your own computer. Anyone who can reach the app could open any workspace by typing its name, so it is switched off automatically in production.

![Annotated dashboard: 1 sidebar menu, 2 search, 3 statistics cards, 4 content workflow, 5 quick actions, 6 recent content, 7 popular templates and activity feed](IMAGES/dashboard-guide.svg)

*Figure 2 — Dashboard (annotated screenshot).*

What you see:

| Area | Meaning |
|---|---|
| **Sidebar** (box 1) | Always on the left: **Dashboard**, **New Generation**, **Templates**, **History**, **Settings**. Underneath: your AI jobs used today and a **New generation** shortcut. On a phone, tap **☰** to open it. |
| **Search** (box 2) | Type a file name or topic and press Enter — opens History filtered by that text. |
| **Your numbers** (box 3) | *Videos analysed*, *Drafts generated*, *Processing success* (completed vs. failed) and *AI jobs (last 24 h)* against your daily limit, each with a 14-day trend line. These are counted from this app only — the app has no access to views or reach on social platforms. |
| **Content Workflow** (box 4) | The four steps. **+ New Project** starts an upload. On wide screens your latest finished video appears on the right — click it to open the drafts. |
| **Quick Actions** (box 5) | Generate Content, Use a Template, Open Latest Drafts, View History. |
| **Recent Content** (box 6) | Your latest videos with their status. The **⋮** menu has **Open** and **Delete**. |
| **Popular Templates / Activity Feed** (box 7) | One-click presets for the upload form (chapter 6) and a list of recent processing events (drafts ready, failures, regenerations). |

The round avatar at the top right opens a menu with your email, **Settings** and **Sign out**.

---

## 5. Upload a video

![Annotated upload screen: 1 file drop zone, 2 optional context form, 3 platform checkboxes, 4 YouTube format, 5 Upload and start analysis button](IMAGES/upload-screen-guide.svg)

*Figure 3 — Upload screen (annotated screenshot).*

1. Click **New Generation** in the sidebar (or **+ New Project** / **Generate Content** on the dashboard).
2. In box **1 · Video**, either **drag** your video file onto the dashed area, or **click** it and choose the file.
   - Allowed: `.mp4 .mov .m4v .webm .mkv .avi`.
   - The size and length limits are printed in the box (defaults: 500 MB, 15 minutes).

✅ *Expected:* the file name and size appear inside the box. To pick a different file, click the box again.

❌ If the type or size is wrong you will see a red message straight away — nothing is uploaded.

---

## 6. Add optional topic, audience, language, tone and context

All of these are **optional** (box **2 · Context**). They help the AI with names and intent, but **the video stays the main source**.

| Field | Example | Tip |
|---|---|---|
| **Topic or subject** | `3 tips for better homemade pasta` | Short and specific works best. |
| **Target audience** | `beginner home cooks` | Who should the copy speak to? |
| **Output language** | `Auto (match the video)` or e.g. `Spanish` | *Auto* uses the language spoken in the video. |
| **Tone** | Friendly, Professional, Energetic, Educational, Humorous, Inspirational, Casual | |
| **Additional context or campaign notes** | `Full recipe is linked in my bio.` | Facts the video doesn't show — offers, links, series name. |

> ⚠️ If your topic does not match what is actually said or shown in the video, the analysis will show a warning such as *"Your topic … was not found in the transcript or visual analysis."* — and the drafts will follow the video.

Tip: set your usual language, tone, audience and platforms once under **Settings** so they are pre-filled every time.

### Templates (optional shortcut)

![Templates page with six preset cards, each showing which drafts it creates, the tone and a context hint, and a Use Template button](IMAGES/screenshots/templates.png)

*Figure 3b — Templates (screenshot).*

A **template** fills in the platforms, YouTube format, tone and a context hint for a type of video — for example *Gaming Video Pack* (YouTube long-form + Shorts + TikTok, energetic) or *Shorts Pack* (all four vertical-video platforms).

- Open **Templates** in the sidebar and click **Use Template**, or click **Use Template** under *Popular Templates* on the dashboard, or pick one from **Start from a template** at the top of box 2 on the upload screen.
- A template never replaces a topic or notes you already typed, and you can change every option afterwards.
- Templates do not change how the video is analysed; they only save you clicks.

---

## 7. Choose platforms and YouTube format

In box **3 · Platforms** (Figure 3, boxes 3 and 4):

1. Tick each platform you want: **YouTube**, **Instagram Reels**, **TikTok**, **Facebook Reels**. At least one is required.
2. If YouTube is ticked, choose the **YouTube format**:
   - **Shorts** — vertical videos under ~3 minutes.
   - **Long-form** — standard videos.
   - Tick both to get two separate YouTube drafts.

Each tick becomes its own tab of results — drafts are written separately for each platform, not copied across.

---

## 8. Start the analysis and understand processing states

1. Click **Upload & start analysis** (Figure 3, box 5).
2. A progress bar shows the upload. Click **Cancel** to stop it.
3. When the upload finishes you are taken to the **generation page**, which updates itself every 2 seconds.

![Processing states diagram: Uploaded, Queued, Processing, Analyzed, Generating, Completed, with Failed and Retry](IMAGES/processing-states.svg)

*Figure 4 — Processing states (diagram).*

| State | What is happening | What you do |
|---|---|---|
| **Uploaded** | File checked and stored privately. | Nothing. (If it stays here, click **Start analysis**.) |
| **Queued** | Waiting for a free worker. | Wait. |
| **Processing** | Reading the video, sampling frames, transcribing speech, analysing visuals. The current step and a % are shown. | Wait — you may leave the page; work continues. |
| **Analyzed** | Transcript and visual summary saved. | Wait. |
| **Generating** | Writing one draft per platform. | Wait. |
| **Completed** ✓ | Drafts are ready. | Review them (chapters 9–12). |
| **Failed** ! | Something went wrong. A red panel shows the reason, an error code and the step. | Click **Retry** if offered (see below). |

Typical time: under a minute for a short clip in real AI mode; a few seconds in mock mode.

### When something fails

![Generation page in the Failed state showing the error message, error code and a Retry button](IMAGES/screenshots/processing-failed.png)

*Figure 5 — A failed generation (screenshot). Here a silent screen recording was uploaded without a topic, so there was nothing reliable to write about.*

- **Retry** appears for recoverable errors (provider timeout, server restart, missing evidence…). Retrying never deletes drafts you already have for other platforms.
- For *insufficient evidence*, a **topic box** appears — type what the video is about, then click **Retry**.
- If there is no Retry button (e.g. the file is corrupt or too long), delete the video and upload a fixed file.

---

## 9. Review the transcript and video analysis

![Annotated generation page: 1 export and delete buttons, 2 processing status steps, 3 limitations box](IMAGES/analysis-screen-guide.svg)

*Figure 6 — Status and video analysis (annotated screenshot).*

The **Video analysis** card shows exactly what the app found:

- **Duration, resolution (vertical/horizontal), size.**
- **Evidence used:** *Video content* (speech and/or visuals were analysed), *Your topic/context only*, or *None*.
- **Limitations** (box 3): every step that could not be done, e.g. *"The video has no audio track"* or *"Speech transcription was not performed: AI_PROVIDER=mock"*. Read these — they explain why a draft might be generic.
- **Transcript** with a status badge (*Transcribed*, *No audio track*, *No speech detected*, *Not performed*, *Failed*). Use **Copy** to copy the full transcript.
- **Visual analysis** — a short description of what is visible, plus any on-screen text it could read.
- **Sampled frames** — the actual still images that were analysed, with their time in the video. Hover a frame to see its description (real AI mode).

---

## 10. Review and edit platform results

![Annotated results area: 1 platform tabs, 2 copy all and regenerate platform buttons, 3 an editable field with character counter, 4 per-field regenerate and copy, 5 save bar](IMAGES/results-screen-guide.svg)

*Figure 7 — Results (annotated screenshot).*

1. Scroll down to **Platform drafts**.
2. Click a **tab** (box 1) to switch platform: *YouTube Shorts*, *YouTube (long-form)*, *Instagram Reels*, *TikTok*, *Facebook Reels*. A tab marked **• edited** contains your changes.
3. Grey/yellow **notes** at the top of a card are the generator's caveats (for example "No speech or visuals were analysed"). They are never copied.
4. **Edit any field** (box 3) by clicking into it and typing.
   - The counter on the right shows characters (e.g. `35/150`) or items (e.g. `4/10 items`) against the platform limit. It turns **red** if you go over.
   - **Lists** (keywords, tags): one per line or comma-separated.
   - **Hashtags**: separated by spaces or commas — the `#` is added for you, spaces inside a tag are removed.
5. Use the **save bar** at the bottom of the card (box 5):

| Button | What it does |
|---|---|
| **Save changes** | Saves your edits (they are checked against platform limits). The version number goes up. |
| **Discard** | Throws away unsaved typing. |
| **Revert to generated** | Removes your saved edits and restores the AI's version. |

✅ *Expected after saving:* "edited by you" under the platform name and **• edited** on the tab.

---

## 11. Copy one field or all platform content

- **One field:** click **Copy** next to the field (Figure 7, box 4). The button briefly shows **Copied ✓**.
- **All fields of a platform:** click **Copy all** at the top of the card (Figure 7, box 2). You get a block like:

  ```
  TIKTOK

  Opening hook:
  Your pasta is missing this one step

  Caption:
  …

  Hashtags:
  #HomemadePasta #Pasta
  ```

  Paste it into the platform's upload screen and adjust as needed. Notes are not included.
- **Everything, as a file:** **Export .md** (Markdown, nice for documents) or **Export .json** (for other tools) at the top of the page (Figure 6, box 1).

Copy uses what is currently in the editor, including unsaved changes.

---

## 12. Regenerate a platform or a single field

- **One field:** click **↻ Regenerate** next to the field (Figure 7, box 4). Only that field changes; all other fields — including your saved edits — stay the same.
- **Whole platform:** click **↻ Regenerate platform** (Figure 7, box 2). This writes a fresh draft for that platform only and **replaces your edits for that platform** (you will be asked to confirm). Other platforms are untouched.
- **Guide the rewrite:** open *Optional instructions for regeneration* under the fields and type something like *"shorter and more playful"* or *"mention the free download"* before clicking a regenerate button.
- **More platforms later:** at the bottom of the page, **Generate more platforms** lets you add platforms you did not pick at first. The saved analysis is reused — the video is not processed again.

> Regenerate buttons are disabled while you have unsaved changes. Save or discard first.
> Every regeneration counts towards your daily AI job limit.

---

## 13. Find previous generations

![Annotated history page: 1 main menu, 2 search box, 3 list of generations, 4 Open and Delete buttons](IMAGES/history-delete-guide.svg)

*Figure 8 — History (annotated screenshot).*

1. Click **History** in the sidebar (box 1) — or type in the **search** box at the top of any page and press Enter.
2. Your videos are listed newest first, with thumbnail, topic or file name, platforms, number of drafts, **status** and date (box 3).
3. Type part of a file name or topic into **Search** and press Enter (box 2).
4. Click **Open** (box 4) to return to the generation page — all drafts and edits are there.
5. Use **Previous / Next** at the bottom if you have more than 20 videos.

---

## 14. Delete a video and its data

You can delete from **History** (**Delete** in the row, Figure 8 box 4) or from the generation page (**Delete**, Figure 6 box 1).

1. Click **Delete**.
2. A confirmation box asks *"Permanently delete … This cannot be undone."* Click **OK**.

✅ *Expected:* the row disappears and a green "Deleted …" message appears.

What is removed: the original video file, the sampled frames and thumbnail, the transcript and analysis, all drafts and edits, and the job records. **There is no undo.** Export first if you want to keep the text.

You cannot delete a video while it is actively processing — wait until it is Completed or Failed.

---

## 15. Troubleshooting

| Problem | What it means | What to do |
|---|---|---|
| "Cannot reach the server. Is the backend running?" | The browser cannot talk to the API. | Start the backend (chapter 3). Check <http://localhost:8000/api/v1/health>. If the frontend runs on another address, the backend's `CORS_ORIGINS` must include it. |
| Red banner "FFmpeg is not installed on the server" | The backend can't read videos. | Install FFmpeg and restart the backend (README → Prerequisites). |
| "Unsupported file type" | Extension not allowed. | Convert to MP4 (H.264/AAC). |
| "The file is larger than the … MB limit" / "… minutes long; the limit is …" | Over the configured limits. | Trim or compress the video, or ask the administrator to raise `MAX_UPLOAD_MB` / `MAX_DURATION_SECONDS`. |
| "The file content does not look like a valid video…" / "could not be read as a video" | The file is damaged or renamed from another type. | Re-export the video from your editor. |
| Stuck on **Queued** for minutes | No worker is running (production setup). | Start the Celery worker (README → Production). |
| Failed with `insufficient_evidence` | No speech, no usable visuals, and no topic. | Type a topic in the box that appears and click **Retry**. |
| Failed with `ai_auth_failed` | The OpenAI key is wrong or revoked. | Administrator: fix `OPENAI_API_KEY`, restart the backend, then **Retry**. |
| Failed with `ai_rate_limited` | Provider quota or rate limit reached. | Wait, check billing, then **Retry**. |
| Failed with `ai_model_not_found` | The configured model name is not available to this key. | Administrator: change `OPENAI_*_MODEL` values. |
| Failed with `interrupted` | The server restarted while working. | Click **Retry**. |
| "You have reached the limit of N AI jobs per 24 hours" | Daily quota. | Wait, or the administrator can raise `DAILY_JOB_QUOTA`. |
| "Too many requests" | Rate limit protection. | Wait for the number of seconds shown. |
| Transcript says "Not performed (mock mode)" | No API key configured. | Expected in mock mode — see chapter 2. |
| Drafts feel generic | Little evidence (no speech, mock mode, very short clip). | Read **Limitations**, add a topic/context, or use real AI mode. |
| "Your session has expired" | Login is older than 7 days. | Sign in again. |

### What to share when asking for help

Please send:

1. What you clicked and what you expected.
2. The **exact message** shown, plus the **error code** and **stage** from the red panel.
3. The time it happened, and the browser you use.
4. The output of <http://localhost:8000/api/v1/health> (it contains no secrets).
5. For administrators: the backend log lines around that time (they contain IDs, not transcripts or keys).

**Never** send your password, API keys, or the contents of the `.env` file.

---

## 16. Privacy, storage and API cost notes

**Privacy & storage**

- Videos are stored **privately** (a server folder or a private cloud bucket). They are never public; images are only shown to the signed-in owner.
- Every video, job and draft is tied to your account — other users cannot see or open them.
- Data is kept **until you delete it**. Deleting removes the video, frames, analysis and drafts permanently.
- Temporary working files are deleted after each processing job.
- Server logs record IDs and error types — **not** transcripts, captions, API keys or video content.
- In real AI mode, the extracted audio and up to `FRAME_SAMPLE_COUNT` (default 8) small frames are sent to OpenAI for processing, along with your topic/context. Check OpenAI's data-usage policy and do not upload videos you are not allowed to share with a processor.

**API cost (real AI mode)** — paid by whoever owns the OpenAI key. Per video, roughly:

| Step | What is billed | Scales with |
|---|---|---|
| Transcription | Audio minutes | Video length |
| Visual analysis | One vision request with ≤ 8 low-detail images | `FRAME_SAMPLE_COUNT` |
| Generation | One text request per selected platform/format (plus an occasional repair retry) | Number of platforms |
| Regeneration | One text request each time you click a regenerate button | Your usage |

Ways to keep costs down: pick only the platforms you need, keep `FRAME_SAMPLE_COUNT` low, set `MAX_DURATION_SECONDS`, and use `DAILY_JOB_QUOTA`. Check current prices on the OpenAI pricing page; this guide does not quote prices because they change.
