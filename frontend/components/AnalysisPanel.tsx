"use client";

import AuthedImage from "./AuthedImage";
import CopyButton from "./CopyButton";
import { formatBytes, formatDuration } from "@/lib/format";
import type { Analysis, Video } from "@/lib/types";

const TRANSCRIPT_STATUS: Record<string, string> = {
  completed: "Transcribed",
  no_audio: "No audio track",
  no_speech: "No speech detected",
  unavailable: "Not performed (mock mode)",
  failed: "Failed",
};
const VISUAL_STATUS: Record<string, string> = {
  completed: "Analysed",
  no_frames: "No frames extracted",
  unavailable: "Not performed (mock mode)",
  failed: "Failed",
};

function Pill({ ok, children }: { ok: boolean; children: React.ReactNode }) {
  return (
    <span
      className={`rounded-full px-2 py-0.5 text-xs font-medium ${ok ? "bg-emerald-500/15 text-emerald-300" : "bg-amber-500/15 text-amber-200"}`}
    >
      {children}
    </span>
  );
}

/** What the system actually found in the video — and what it could not analyse. */
export default function AnalysisPanel({ video, analysis }: { video: Video; analysis: Analysis }) {
  const brief = analysis.content_brief as { evidence_level?: string; video_keywords?: string[]; output_language?: string };
  const orientation = (analysis.media_info.orientation as string) ?? "unknown";
  return (
    <section className="card p-5" aria-label="Video analysis" data-guide="analysis-panel">
      <h2 className="text-lg font-semibold">Video analysis</h2>
      <dl className="mt-3 grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
        <div>
          <dt className="text-slate-400">Duration</dt>
          <dd className="font-medium">{formatDuration(video.duration_seconds)}</dd>
        </div>
        <div>
          <dt className="text-slate-400">Resolution</dt>
          <dd className="font-medium">
            {video.width}×{video.height} ({orientation})
          </dd>
        </div>
        <div>
          <dt className="text-slate-400">Size</dt>
          <dd className="font-medium">{formatBytes(video.size_bytes)}</dd>
        </div>
        <div>
          <dt className="text-slate-400">Evidence used</dt>
          <dd className="font-medium">
            {brief.evidence_level === "video"
              ? "Video content"
              : brief.evidence_level === "user_context_only"
                ? "Your topic/context only"
                : "None"}
          </dd>
        </div>
      </dl>

      {analysis.warnings.length > 0 && (
        <div className="mt-4 rounded-lg border border-amber-500/30 bg-amber-500/10 p-3" data-guide="analysis-warnings">
          <p className="text-sm font-semibold text-amber-200">Limitations</p>
          <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-amber-200">
            {analysis.warnings.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <div>
          <div className="mb-1 flex items-center justify-between">
            <h3 className="text-sm font-semibold">
              Transcript{" "}
              <Pill ok={analysis.transcript_status === "completed"}>
                {TRANSCRIPT_STATUS[analysis.transcript_status] ?? analysis.transcript_status}
              </Pill>
            </h3>
            {analysis.transcript && <CopyButton text={analysis.transcript} ariaLabel="Copy transcript" />}
          </div>
          {analysis.transcript ? (
            <div className="max-h-48 overflow-y-auto whitespace-pre-wrap rounded-lg bg-white/[0.03] p-3 text-sm text-slate-200">
              {analysis.transcript}
            </div>
          ) : (
            <p className="rounded-lg bg-white/[0.03] p-3 text-sm italic text-slate-400">No transcript available.</p>
          )}
          {analysis.transcript_language && (
            <p className="hint">Detected language: {analysis.transcript_language}</p>
          )}
        </div>
        <div>
          <h3 className="mb-1 text-sm font-semibold">
            Visual analysis{" "}
            <Pill ok={analysis.visual_status === "completed"}>
              {VISUAL_STATUS[analysis.visual_status] ?? analysis.visual_status}
            </Pill>
          </h3>
          {analysis.visual_summary ? (
            <div className="space-y-2 rounded-lg bg-white/[0.03] p-3 text-sm text-slate-200">
              <p>{analysis.visual_summary}</p>
              {analysis.on_screen_text.length > 0 && (
                <p>
                  <span className="font-medium">On-screen text:</span> {analysis.on_screen_text.join(" · ")}
                </p>
              )}
            </div>
          ) : (
            <p className="rounded-lg bg-white/[0.03] p-3 text-sm italic text-slate-400">No visual description available.</p>
          )}
          {brief.video_keywords && brief.video_keywords.length > 0 && (
            <p className="hint">Keywords found in the video: {brief.video_keywords.join(", ")}</p>
          )}
        </div>
      </div>

      {analysis.frames.length > 0 && (
        <div className="mt-4">
          <h3 className="mb-2 text-sm font-semibold">Sampled frames ({analysis.frames.length})</h3>
          <ul className="grid grid-cols-4 gap-2 sm:grid-cols-8">
            {analysis.frames.map((f) => {
              const obs = analysis.visual_observations.find((o) => o.frame === f.index);
              return (
                <li key={f.index} title={obs?.description}>
                  <AuthedImage
                    path={`/api/v1/videos/${video.id}/frames/${f.index}`}
                    alt={obs?.description ?? `Frame at ${f.timestamp.toFixed(1)} seconds`}
                    className="aspect-video w-full rounded-md object-cover"
                  />
                  <p className="mt-0.5 text-center text-[10px] text-slate-400">{f.timestamp.toFixed(1)}s</p>
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </section>
  );
}
