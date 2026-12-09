"""Capture real screenshots of the running app and build the annotated guide images.

This drives the actual UI with Playwright, so every image in docs/IMAGES/screenshots
and every *-guide.svg reflects the implemented interface (not a mockup).

Prerequisites
  * Backend on http://localhost:8000 and frontend on http://localhost:3000 (production build or dev)
  * FFmpeg on PATH, and samples/sample-cooking-tip.mp4 (scripts/make_sample_video.ps1 creates it)
  * pip install playwright   (then either `playwright install chromium` or pass --channel msedge / chrome)

Usage
  python scripts/capture_guide_screenshots.py --channel msedge
"""

from __future__ import annotations

import argparse
import base64
import json
import secrets
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
W, H = 1280, 900


# ----------------------------------------------------------------------------- API helpers
def api(base: str, path: str, token: str | None = None, body: dict | None = None, method: str | None = None):
    req = urllib.request.Request(base + path, method=method or ("POST" if body is not None else "GET"))
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    data = json.dumps(body).encode() if body is not None else None
    with urllib.request.urlopen(req, data=data, timeout=30) as resp:
        raw = resp.read()
        return json.loads(raw) if raw else None


def wait_for_video(base: str, token: str, video_id: str, timeout: int = 180) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        v = api(base, f"/api/v1/videos/{video_id}", token)
        if v["status"] in ("completed", "failed"):
            return v
        time.sleep(1)
    raise TimeoutError("video did not finish processing")


# ----------------------------------------------------------------------------- page helpers
def box(page: Page, selector: str) -> tuple[float, float, float, float]:
    b = page.locator(selector).first.bounding_box()
    if b is None:
        raise RuntimeError(f"element not visible: {selector}")
    return b["x"], b["y"], b["width"], b["height"]


def scroll_to(page: Page, selector: str, offset: int = 16) -> None:
    page.evaluate(
        "([sel, off]) => { const el = document.querySelector(sel); "
        "window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - off); }",
        [selector, offset],
    )
    page.wait_for_timeout(300)


def shot(page: Page, name: str, out: Path) -> Path:
    path = out / "screenshots" / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(path))
    return path


# ----------------------------------------------------------------------------- SVG builder
def _wrap(text: str, width: int = 44) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        if len(cur) + len(word) + 1 > width:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    if cur:
        lines.append(cur)
    return lines


def annotated_svg(png: Path, title: str, notes: list[tuple[str, str, tuple]], dest: Path, H: int = H) -> None:  # noqa: N803
    """Embed a real screenshot and overlay numbered callouts plus a legend."""
    legend_w, header = 430, 64
    img_b64 = base64.b64encode(png.read_bytes()).decode()
    total_w, total_h = W + legend_w, H + header
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" '
        f'viewBox="0 0 {total_w} {total_h}" font-family="Segoe UI, Helvetica, Arial, sans-serif" role="img" '
        f'aria-label="{escape(title)}">',
        f'<rect width="{total_w}" height="{total_h}" fill="#f8fafc"/>',
        f'<text x="20" y="30" font-size="22" font-weight="700" fill="#0f172a">{escape(title)}</text>',
        '<text x="20" y="52" font-size="13" fill="#475569">Screenshot captured from the running application '
        "(local mock mode). Numbered boxes are explained on the right.</text>",
        f'<g transform="translate(0,{header})">',
        f'<image href="data:image/png;base64,{img_b64}" x="0" y="0" width="{W}" height="{H}"/>',
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" fill="none" stroke="#cbd5e1"/>',
    ]
    for i, (_, _, (x, y, w, h)) in enumerate(notes, start=1):
        x, y = max(2, x - 4), max(2, y - 4)
        w, h = min(w + 8, W - x - 2), min(h + 8, H - y - 2)
        cx, cy = max(16, x), max(16, y)
        parts += [
            f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="8" fill="none" '
            'stroke="#e11d48" stroke-width="3"/>',
            f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="15" fill="#e11d48" stroke="#fff" stroke-width="2"/>',
            f'<text x="{cx:.0f}" y="{cy + 5:.0f}" text-anchor="middle" font-size="15" font-weight="700" '
            f'fill="#fff">{i}</text>',
        ]
    parts.append("</g>")
    # legend
    lx, ly = W + 20, header + 10
    parts.append(f'<rect x="{W + 8}" y="{header}" width="{legend_w - 16}" height="{H}" rx="12" fill="#fff" '
                 'stroke="#e2e8f0"/>')
    for i, (label, desc, _) in enumerate(notes, start=1):
        ly += 28
        parts += [
            f'<circle cx="{lx + 14}" cy="{ly - 5}" r="13" fill="#e11d48"/>',
            f'<text x="{lx + 14}" y="{ly}" text-anchor="middle" font-size="14" font-weight="700" fill="#fff">{i}</text>',
            f'<text x="{lx + 36}" y="{ly}" font-size="15" font-weight="700" fill="#0f172a">{escape(label)}</text>',
        ]
        for line in _wrap(desc):
            ly += 19
            parts.append(f'<text x="{lx + 36}" y="{ly}" font-size="13" fill="#334155">{escape(line)}</text>')
        ly += 10
    parts.append("</svg>")
    dest.write_text("\n".join(parts), encoding="utf-8")


# ----------------------------------------------------------------------------- main flow
def make_silent_video() -> Path:
    path = Path(tempfile.mkdtemp()) / "screen-recording.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=24", "-t", "4",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)],
        check=True,
    )
    return path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frontend", default="http://localhost:3000")
    ap.add_argument("--api", default="http://localhost:8000")
    ap.add_argument("--video", default=str(ROOT / "samples" / "sample-cooking-tip.mp4"))
    ap.add_argument("--out", default=str(ROOT / "docs" / "IMAGES"))
    ap.add_argument("--channel", default=None, help="msedge / chrome to use an installed browser")
    args = ap.parse_args()
    out = Path(args.out)

    # A throwaway local account for the screenshots.
    email = f"guide-{secrets.token_hex(3)}@example.com"
    token = api(args.api, "/api/v1/auth/register", body={"email": email, "password": secrets.token_urlsafe(12)})[
        "access_token"
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(channel=args.channel) if args.channel else p.chromium.launch()
        ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
        ctx.add_init_script(f"window.localStorage.setItem('smag.token', {json.dumps(token)});")
        page = ctx.new_page()

        # 1) A failed generation first (so history has two entries): silent video, no topic.
        page.goto(f"{args.frontend}/upload")
        page.wait_for_selector("[data-guide=upload-dropzone]")
        page.set_input_files("[data-testid=file-input]", str(make_silent_video()))
        page.get_by_role("checkbox", name="Instagram Reels").uncheck()
        page.get_by_role("checkbox", name="Facebook Reels").uncheck()
        page.click("[data-guide=start-button]")
        page.wait_for_url("**/generations/**")
        failed_id = page.url.rstrip("/").split("/")[-1]
        wait_for_video(args.api, token, failed_id)
        page.reload()
        page.wait_for_selector("[data-guide=retry-button]")
        page.wait_for_timeout(600)
        shot(page, "processing-failed", out)

        # 2) Upload screen, filled in.
        page.goto(f"{args.frontend}/upload")
        page.wait_for_selector("[data-guide=upload-dropzone]")
        page.set_input_files("[data-testid=file-input]", args.video)
        page.fill("#topic", "3 tips for better homemade pasta")
        page.fill("#audience", "beginner home cooks")
        page.select_option("#tone", "friendly")
        page.fill("#context", "Short kitchen tip. The full recipe is linked in my bio.")
        page.get_by_text("Long-form (standard video)").click()
        page.wait_for_timeout(300)
        upload_png = shot(page, "upload", out)
        annotated_svg(
            upload_png,
            "Upload screen — how to start a new generation",
            [
                ("Choose your video", "Drag a file here or click to browse. Allowed types, size and length "
                 "limits are shown in the box.", box(page, "[data-guide=upload-dropzone]")),
                ("Optional context", "Topic, audience, output language, tone and campaign notes. All optional; "
                 "the video stays the main source.", box(page, "[data-guide=options-form]")),
                ("Pick platforms", "Tick every platform you want drafts for: YouTube, Instagram Reels, TikTok, "
                 "Facebook Reels.", box(page, "[data-guide=platform-picker]")),
                ("YouTube format", "Choose Shorts, Long-form or both. Each gets its own draft.",
                 box(page, "[data-guide=youtube-format]")),
                ("Start", "Uploads the file (progress bar appears) and queues the analysis. Nothing is posted.",
                 box(page, "[data-guide=start-button]")),
            ],
            out / "upload-screen-guide.svg",
        )

        # 3) Run it and wait for completion.
        page.click("[data-guide=start-button]")
        page.wait_for_url("**/generations/**")
        video_id = page.url.rstrip("/").split("/")[-1]
        wait_for_video(args.api, token, video_id)
        page.reload()
        page.wait_for_selector("[data-guide=platform-tabs]")
        page.wait_for_timeout(1200)  # let frame thumbnails load
        analysis_png = shot(page, "analysis", out)
        annotated_svg(
            analysis_png,
            "Generation page — status and video analysis",
            [
                ("Export & delete", "Download all drafts as Markdown/JSON, or permanently delete the video and "
                 "its data.", box(page, "[data-guide=page-actions]")),
                ("Processing status", "Uploaded → Queued → Processing → Analyzed → Generating → Completed. "
                 "Updates automatically.", box(page, "[data-guide=processing-status]")),
                ("Limitations", "Anything that could not be analysed is listed here. Nothing is invented.",
                 box(page, "[data-guide=analysis-warnings]")),
            ],
            out / "analysis-screen-guide.svg",
        )

        # 4) Results: open the TikTok tab and make an edit so the save bar is active.
        scroll_to(page, "[data-guide=platform-tabs]", 70)
        page.get_by_role("tab", name="TikTok").click()
        page.wait_for_timeout(300)
        hook = page.locator("[data-field=hook] input")
        hook.fill("Your pasta is missing this one step")
        page.wait_for_timeout(300)
        scroll_to(page, "[data-guide=platform-tabs]", 150)  # clear the sticky top bar
        results_png = shot(page, "results", out)
        annotated_svg(
            results_png,
            "Results — review, edit, copy and regenerate",
            [
                ("Platform tabs", "One tab per draft. “• edited” marks drafts you have changed.",
                 box(page, "[data-guide=platform-tabs]")),
                ("Copy all / Regenerate platform", "Copy every field of this platform at once, or write a fresh "
                 "draft for this platform only.", box(page, "[data-guide=result-actions]")),
                ("Editable fields", "Click into any field and type. The counter shows characters or items "
                 "against the platform limit.", box(page, "[data-field=hook]")),
                ("Per-field actions", "↻ Regenerate rewrites just this field; Copy puts it on the clipboard.",
                 box(page, "[data-guide=field-actions-caption]")),
                ("Save bar", "Save changes, Discard unsaved edits, or Revert to the generated version.",
                 box(page, "[data-guide=save-bar]")),
            ],
            out / "results-screen-guide.svg",
        )
        page.click("text=Save changes")
        page.wait_for_timeout(800)

        # 5) Dashboard (taller viewport so the whole page fits), templates and history.
        tall = 1240
        page.set_viewport_size({"width": W, "height": tall})
        page.goto(f"{args.frontend}/dashboard")
        page.wait_for_selector("[data-guide=activity] li")
        page.wait_for_timeout(1500)
        dash_png = shot(page, "dashboard", out)
        annotated_svg(
            dash_png,
            "Dashboard — your overview",
            [
                ("Sidebar", "Dashboard, New Generation, Templates, History and Settings. Shows today's AI job usage.",
                 box(page, "[data-guide=main-nav]")),
                ("Search", "Type a file name or topic and press Enter to filter History.", box(page, "form[role=search]")),
                ("Your numbers", "Videos analysed, drafts generated, processing success and AI jobs in the last 24 h, "
                 "with 14-day trend lines. Counted from this app only — no social-media views.",
                 box(page, "[data-guide=stats]")),
                ("Content workflow", "The four steps. + New Project starts an upload; your latest finished video (wide screens) is "
                 "shown on the right.", box(page, "[data-guide=workflow]")),
                ("Quick actions", "Shortcuts: generate content, use a template, open latest drafts, history.",
                 box(page, "[data-guide=quick-actions]")),
                ("Recent content", "Latest videos with status. The ⋮ menu opens or deletes a video.",
                 box(page, "[data-guide=recent]")),
                ("Templates & activity", "Popular templates pre-fill the upload form. The feed lists recent processing "
                 "and regeneration events.", box(page, "[data-guide=popular-templates]")),
            ],
            out / "dashboard-guide.svg",
            H=tall,
        )
        page.set_viewport_size({"width": W, "height": H})
        page.goto(f"{args.frontend}/templates")
        page.wait_for_selector("[data-guide=templates-grid]")
        page.wait_for_timeout(600)
        shot(page, "templates", out)

        page.goto(f"{args.frontend}/history")
        page.wait_for_selector("[data-guide=history-row-actions]")
        page.wait_for_timeout(1200)
        history_png = shot(page, "history", out)
        annotated_svg(
            history_png,
            "History — find and delete previous generations",
            [
                ("Sidebar menu", "Open History from the left sidebar at any time.", box(page, "[data-guide=main-nav]")),
                ("Search", "Filter by file name or topic.", box(page, "[data-guide=history-search]")),
                ("Your generations", "Newest first, with status, platforms and number of drafts.",
                 box(page, "[data-guide=history-table]")),
                ("Open / Delete", "Open shows the drafts again. Delete asks for confirmation, then permanently "
                 "removes the video, frames, analysis and drafts.", box(page, "[data-guide=history-row-actions]")),
            ],
            out / "history-delete-guide.svg",
        )

        page.goto(f"{args.frontend}/login")
        page.evaluate("window.localStorage.clear()")
        page.goto(f"{args.frontend}/login")
        page.wait_for_selector("text=Sign in")
        shot(page, "login", out)
        browser.close()
    print(f"Screenshots written to {out}")


if __name__ == "__main__":
    main()
