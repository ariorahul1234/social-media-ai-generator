"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState } from "react";
import AppShell from "@/components/AppShell";
import { UploadIcon } from "@/components/Icons";
import PlatformPicker from "@/components/PlatformPicker";
import { api, errorMessage, uploadVideo } from "@/lib/api";
import { LANGUAGES, TONES, formatBytes } from "@/lib/format";
import { TEMPLATES, applyTemplate, findTemplate } from "@/lib/templates";
import type { GenerationOptions, Health } from "@/lib/types";

const DEFAULT_EXTS = [".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"];

export default function UploadPage() {
  return (
    <Suspense>
      <UploadForm />
    </Suspense>
  );
}

function UploadForm() {
  const router = useRouter();
  const params = useSearchParams();
  const [templateKey, setTemplateKey] = useState<string>(params.get("template") ?? "");
  const inputRef = useRef<HTMLInputElement>(null);
  const abortRef = useRef<(() => void) | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [health, setHealth] = useState<Health | null>(null);
  const [opts, setOpts] = useState<GenerationOptions>({
    topic: "",
    audience: "",
    language: "auto",
    tone: "friendly",
    context: "",
    platforms: ["youtube", "instagram", "tiktok", "facebook"],
    youtube_formats: ["shorts"],
  });
  const [progress, setProgress] = useState<number | null>(null);
  const [phase, setPhase] = useState<"idle" | "uploading" | "queueing">("idle");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.health().then(setHealth).catch(() => undefined);
    api
      .getSettings()
      .then((s) =>
        setOpts((o) => {
          const withDefaults: GenerationOptions = {
            ...o,
            language: s.default_language || "auto",
            tone: s.default_tone || o.tone,
            audience: s.default_audience || "",
            platforms: s.default_platforms.length ? s.default_platforms : o.platforms,
            youtube_formats: s.default_youtube_formats.length ? s.default_youtube_formats : o.youtube_formats,
          };
          const t = findTemplate(params.get("template"));
          return t ? applyTemplate(withDefaults, t) : withDefaults;
        }),
      )
      .catch(() => {
        const t = findTemplate(params.get("template"));
        if (t) setOpts((o) => applyTemplate(o, t));
      });
  }, [params]);

  const chooseTemplate = (key: string) => {
    setTemplateKey(key);
    const t = findTemplate(key);
    if (t) setOpts((o) => applyTemplate(o, t));
  };

  const exts = health?.limits.allowed_extensions ?? DEFAULT_EXTS;
  const maxMb = health?.limits.max_upload_mb ?? 500;
  const maxMin = Math.round((health?.limits.max_duration_seconds ?? 900) / 60);

  const pick = (f: File | undefined | null) => {
    setError(null);
    if (!f) return;
    const ext = "." + (f.name.split(".").pop() ?? "").toLowerCase();
    if (!exts.includes(ext)) return setError(`Unsupported file type. Allowed: ${exts.join(", ")}`);
    if (f.size > maxMb * 1024 * 1024) return setError(`The file is larger than the ${maxMb} MB limit.`);
    setFile(f);
  };

  const set = <K extends keyof GenerationOptions>(key: K, value: GenerationOptions[K]) =>
    setOpts((o) => ({ ...o, [key]: value }));

  const valid =
    !!file && opts.platforms.length > 0 && (!opts.platforms.includes("youtube") || opts.youtube_formats.length > 0);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !valid) return;
    setError(null);
    setPhase("uploading");
    setProgress(0);
    try {
      const { promise, abort } = uploadVideo({ file, options: opts }, setProgress);
      abortRef.current = abort;
      const video = await promise;
      setPhase("queueing");
      await api.analyze(video.id);
      router.push(`/generations/${video.id}`);
    } catch (err) {
      setError(errorMessage(err));
      setPhase("idle");
      setProgress(null);
    } finally {
      abortRef.current = null;
    }
  };

  const busy = phase !== "idle";

  return (
    <AppShell>
      <h1 className="text-2xl font-bold text-white">New generation</h1>
      <p className="text-sm text-slate-400">
        Upload a video, optionally describe it, pick platforms, then start the analysis.
      </p>

      <form onSubmit={submit} className="mt-6 grid gap-6 lg:grid-cols-5">
        <div className="space-y-6 lg:col-span-3">
          <section className="card p-5">
            <h2 className="mb-3 font-semibold">1. Video</h2>
            <div
              data-guide="upload-dropzone"
              role="button"
              tabIndex={0}
              aria-label="Choose a video file"
              onClick={() => !busy && inputRef.current?.click()}
              onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && !busy && inputRef.current?.click()}
              onDragOver={(e) => {
                e.preventDefault();
                setDragging(true);
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragging(false);
                if (!busy) pick(e.dataTransfer.files?.[0]);
              }}
              className={`grid cursor-pointer place-items-center rounded-xl border-2 border-dashed p-8 text-center transition ${
                dragging ? "border-brand-500 bg-brand-500/15" : "border-white/15 bg-white/[0.03] hover:border-brand-500"
              }`}
            >
              <input
                ref={inputRef}
                type="file"
                accept={["video/*", ...exts].join(",")}
                className="hidden"
                onChange={(e) => pick(e.target.files?.[0])}
                data-testid="file-input"
              />
              {file ? (
                <div>
                  <p className="font-medium">{file.name}</p>
                  <p className="text-sm text-slate-400">{formatBytes(file.size)} · click to choose a different file</p>
                </div>
              ) : (
                <div>
                  <span className="icon-tile mx-auto mb-3 h-12 w-12 bg-brand-500/20 text-brand-300 ring-1 ring-brand-500/40">
                    <UploadIcon className="h-6 w-6" />
                  </span>
                  <p className="font-medium">Drag a video here, or click to browse</p>
                  <p className="mt-1 text-sm text-slate-400">
                    {exts.join(", ")} · up to {maxMb} MB · up to {maxMin} minutes
                  </p>
                </div>
              )}
            </div>
          </section>

          <section className="card space-y-4 p-5" data-guide="options-form">
            <div>
              <h2 className="font-semibold">2. Context (optional)</h2>
              <p className="text-xs text-slate-400">
                Helps the AI with names and intent. The video itself stays the main source; if your topic contradicts
                it you will see a warning.
              </p>
            </div>
            <div>
              <label htmlFor="template" className="label">
                Start from a template
              </label>
              <select
                id="template"
                className="input"
                value={templateKey}
                onChange={(e) => chooseTemplate(e.target.value)}
              >
                <option value="">No template</option>
                {TEMPLATES.map((t) => (
                  <option key={t.key} value={t.key}>
                    {t.name}
                  </option>
                ))}
              </select>
              <p className="hint">Pre-fills platforms, tone and a context hint. You can still change everything.</p>
            </div>
            <div>
              <label htmlFor="topic" className="label">
                Topic or subject
              </label>
              <input
                id="topic"
                className="input"
                maxLength={300}
                placeholder="e.g. 3 easy sourdough shaping techniques"
                value={opts.topic ?? ""}
                onChange={(e) => set("topic", e.target.value)}
              />
            </div>
            <div className="grid gap-4 sm:grid-cols-3">
              <div className="sm:col-span-1">
                <label htmlFor="audience" className="label">
                  Target audience
                </label>
                <input
                  id="audience"
                  className="input"
                  maxLength={300}
                  placeholder="e.g. beginner home bakers"
                  value={opts.audience ?? ""}
                  onChange={(e) => set("audience", e.target.value)}
                />
              </div>
              <div>
                <label htmlFor="language" className="label">
                  Output language
                </label>
                <select
                  id="language"
                  className="input"
                  value={opts.language}
                  onChange={(e) => set("language", e.target.value)}
                >
                  {LANGUAGES.map((l) => (
                    <option key={l} value={l}>
                      {l === "auto" ? "Auto (match the video)" : l}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="tone" className="label">
                  Tone
                </label>
                <select id="tone" className="input" value={opts.tone ?? ""} onChange={(e) => set("tone", e.target.value)}>
                  {TONES.map((t) => (
                    <option key={t} value={t}>
                      {t[0].toUpperCase() + t.slice(1)}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div>
              <label htmlFor="context" className="label">
                Additional context or campaign notes
              </label>
              <textarea
                id="context"
                className="input"
                rows={3}
                maxLength={2000}
                placeholder="e.g. Part 2 of my bread series. Mention the free recipe PDF in my bio."
                value={opts.context ?? ""}
                onChange={(e) => set("context", e.target.value)}
              />
            </div>
          </section>
        </div>

        <div className="space-y-6 lg:col-span-2">
          <section className="card p-5">
            <h2 className="mb-3 font-semibold">3. Platforms</h2>
            <PlatformPicker
              platforms={opts.platforms}
              youtubeFormats={opts.youtube_formats}
              onChange={(platforms, youtube_formats) => setOpts((o) => ({ ...o, platforms, youtube_formats }))}
            />
          </section>

          <section className="card p-5">
            <h2 className="mb-3 font-semibold">4. Start</h2>
            {error && (
              <p role="alert" className="mb-3 rounded-lg bg-red-500/10 p-2 text-sm text-red-300">
                {error}
              </p>
            )}
            {progress !== null && (
              <div className="mb-3" aria-live="polite">
                <div className="mb-1 flex justify-between text-sm text-slate-300">
                  <span>{phase === "queueing" ? "Starting analysis…" : "Uploading…"}</span>
                  <span>{Math.round(progress * 100)}%</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-white/5" role="progressbar"
                  aria-valuenow={Math.round(progress * 100)} aria-valuemin={0} aria-valuemax={100}>
                  <div className="h-full bg-brand-600 transition-all" style={{ width: `${progress * 100}%` }} />
                </div>
              </div>
            )}
            <div className="flex gap-2">
              <button type="submit" className="btn-primary flex-1" disabled={!valid || busy} data-guide="start-button">
                {busy ? "Working…" : "Upload & start analysis"}
              </button>
              {phase === "uploading" && (
                <button type="button" className="btn-secondary" onClick={() => abortRef.current?.()}>
                  Cancel
                </button>
              )}
            </div>
            <p className="hint">
              Nothing is posted anywhere. You will review and copy the drafts yourself.
            </p>
          </section>
        </div>
      </form>
    </AppShell>
  );
}
