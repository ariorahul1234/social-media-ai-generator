"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import AnalysisPanel from "@/components/AnalysisPanel";
import AppShell from "@/components/AppShell";
import PlatformPicker from "@/components/PlatformPicker";
import ProcessingStatus from "@/components/ProcessingStatus";
import ResultCard from "@/components/ResultCard";
import StatusBadge from "@/components/StatusBadge";
import { api, downloadExport, errorMessage } from "@/lib/api";
import { formatDate, isActive } from "@/lib/format";
import type { Platform, Result, TargetSpec, Video, YouTubeFormat } from "@/lib/types";

const POLL_MS = 2000;

export default function GenerationPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [video, setVideo] = useState<Video | null>(null);
  const [results, setResults] = useState<Result[]>([]);
  const [specs, setSpecs] = useState<TargetSpec[]>([]);
  const [tab, setTab] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [retrying, setRetrying] = useState(false);
  const [retryTopic, setRetryTopic] = useState("");
  const [morePlatforms, setMorePlatforms] = useState<Platform[]>([]);
  const [moreFormats, setMoreFormats] = useState<YouTubeFormat[]>(["shorts"]);
  const [generating, setGenerating] = useState(false);

  const load = useCallback(async () => {
    try {
      const v = await api.getVideo(id);
      setVideo(v);
      if (!isActive(v.latest_job?.state) && !isActive(v.status)) {
        const r = await api.results(id);
        setResults(r);
        setTab((t) => (t && r.some((x) => x.target === t) ? t : (r[0]?.target ?? null)));
      }
      return v;
    } catch (err) {
      setError(errorMessage(err));
      return null;
    }
  }, [id]);

  useEffect(() => {
    api.platforms().then(setSpecs).catch(() => undefined);
    load();
  }, [load]);

  // Poll while a background job is running.
  const running = !!video && (isActive(video.latest_job?.state) || isActive(video.status));
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(load, POLL_MS);
    return () => clearInterval(timer);
  }, [running, load]);

  const retry = async () => {
    if (!video) return;
    setRetrying(true);
    setError(null);
    try {
      await api.analyze(video.id, retryTopic.trim() ? { ...video.options, topic: retryTopic.trim() } : undefined);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setRetrying(false);
    }
  };

  const generateMore = async () => {
    if (!video || morePlatforms.length === 0) return;
    setGenerating(true);
    setError(null);
    try {
      await api.generate(video.id, morePlatforms, moreFormats);
      setMorePlatforms([]);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setGenerating(false);
    }
  };

  const remove = async () => {
    if (!video) return;
    if (!window.confirm(`Permanently delete "${video.original_filename}", its analysis and all drafts? This cannot be undone.`))
      return;
    try {
      await api.deleteVideo(video.id);
      router.replace("/history");
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  if (!video) {
    return (
      <AppShell>
        {error ? (
          <div className="card p-6">
            <p role="alert" className="text-red-300">{error}</p>
            <Link href="/history" className="btn-secondary mt-4">Back to history</Link>
          </div>
        ) : (
          <p className="text-slate-400">Loading…</p>
        )}
      </AppShell>
    );
  }

  const job = video.latest_job;
  const specByKey = Object.fromEntries(specs.map((s) => [s.key, s]));
  const active = results.find((r) => r.target === tab) ?? results[0];
  const existingTargets = results.map((r) => r.target);
  const stem = video.original_filename.replace(/\.[^.]+$/, "");

  return (
    <AppShell>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <Link href="/history" className="text-sm text-brand-300 hover:underline">
            ← History
          </Link>
          <h1 className="mt-1 truncate text-2xl font-semibold">{video.options.topic || video.original_filename}</h1>
          <p className="text-sm text-slate-400">
            {video.original_filename} · uploaded {formatDate(video.created_at)} <StatusBadge status={video.status} />
          </p>
        </div>
        <div className="flex flex-wrap gap-2" data-guide="page-actions">
          <button
            className="btn-secondary"
            disabled={results.length === 0}
            onClick={() => downloadExport(video.id, "markdown", `${stem}-social.md`).catch((e) => setError(errorMessage(e)))}
          >
            Export .md
          </button>
          <button
            className="btn-secondary"
            disabled={results.length === 0}
            onClick={() => downloadExport(video.id, "json", `${stem}-social.json`).catch((e) => setError(errorMessage(e)))}
          >
            Export .json
          </button>
          <button className="btn-danger" onClick={remove} disabled={job?.state === "processing"} data-guide="delete-button">
            Delete
          </button>
        </div>
      </div>

      {error && (
        <p role="alert" className="mt-3 rounded-lg bg-red-500/10 p-2 text-sm text-red-300">
          {error}
        </p>
      )}

      <div className="mt-6 space-y-6">
        <ProcessingStatus status={video.status} job={job} onRetry={retry} retrying={retrying} />

        {video.status === "failed" && job?.error_code === "insufficient_evidence" && (
          <div className="card p-4">
            <label htmlFor="retry-topic" className="label">
              Add a topic so drafts can be written, then click Retry
            </label>
            <input
              id="retry-topic"
              className="input"
              maxLength={300}
              placeholder="What is this video about?"
              value={retryTopic}
              onChange={(e) => setRetryTopic(e.target.value)}
            />
          </div>
        )}

        {video.analysis && <AnalysisPanel video={video} analysis={video.analysis} />}

        {results.length > 0 && active && (
          <section aria-label="Platform drafts">
            <h2 className="mb-2 text-lg font-semibold">Platform drafts</h2>
            <div role="tablist" aria-label="Platforms" className="mb-3 flex flex-wrap gap-2" data-guide="platform-tabs">
              {results.map((r) => (
                <button
                  key={r.target}
                  role="tab"
                  aria-selected={r.target === active.target}
                  aria-controls={`panel-${r.target}`}
                  id={`tab-${r.target}`}
                  onClick={() => setTab(r.target)}
                  className={`rounded-full border px-3 py-1.5 text-sm font-medium ${
                    r.target === active.target
                      ? "border-brand-600 bg-brand-600 text-white"
                      : "border-white/15 bg-ink-900 text-slate-200 hover:bg-white/[0.03]"
                  }`}
                >
                  {r.label}
                  {r.is_edited && <span className="ml-1 text-xs opacity-80">• edited</span>}
                </button>
              ))}
            </div>
            <div role="tabpanel" id={`panel-${active.target}`} aria-labelledby={`tab-${active.target}`}>
              {specByKey[active.target] && (
                <ResultCard
                  key={`${active.id}-${active.version}`}
                  result={active}
                  spec={specByKey[active.target]}
                  onUpdated={(r) => setResults((rs) => rs.map((x) => (x.id === r.id ? r : x)))}
                />
              )}
            </div>
          </section>
        )}

        {video.analysis && !running && existingTargets.length < 5 && (
          <section className="card p-5" aria-label="Generate more platforms">
            <h2 className="font-semibold">Generate more platforms</h2>
            <p className="mb-3 text-sm text-slate-400">Uses the saved analysis — the video is not processed again.</p>
            <PlatformPicker
              platforms={morePlatforms}
              youtubeFormats={moreFormats}
              disabledTargets={existingTargets}
              onChange={(p, f) => {
                setMorePlatforms(p);
                setMoreFormats(f);
              }}
            />
            <button
              className="btn-primary mt-3"
              onClick={generateMore}
              disabled={generating || morePlatforms.length === 0 || (morePlatforms.includes("youtube") && moreFormats.length === 0)}
            >
              {generating ? "Starting…" : "Generate"}
            </button>
          </section>
        )}
      </div>
    </AppShell>
  );
}
