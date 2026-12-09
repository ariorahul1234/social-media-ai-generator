"use client";

import { STAGE_LABELS } from "@/lib/format";
import type { Job, VideoStatus } from "@/lib/types";

const STEPS: { key: VideoStatus; label: string }[] = [
  { key: "uploaded", label: "Uploaded" },
  { key: "queued", label: "Queued" },
  { key: "processing", label: "Processing" },
  { key: "analyzed", label: "Analyzed" },
  { key: "generating", label: "Generating" },
  { key: "completed", label: "Completed" },
];
const ORDER = STEPS.map((s) => s.key);

interface Props {
  status: VideoStatus;
  job: Job | null;
  onRetry?: () => void;
  retrying?: boolean;
}

/** Status stepper + progress bar + recoverable error panel. */
export default function ProcessingStatus({ status, job, onRetry, retrying }: Props) {
  const failed = status === "failed";
  const reached = failed ? -1 : ORDER.indexOf(status);
  const progress = job?.progress ?? (status === "completed" ? 100 : 0);
  const running = job && (job.state === "queued" || job.state === "processing");

  return (
    <section className="card p-5" aria-label="Processing status" data-guide="processing-status">
      <ol className="flex flex-wrap items-center gap-x-2 gap-y-2 text-xs sm:text-sm">
        {STEPS.map((s, i) => {
          const done = !failed && i < reached;
          const current = !failed && i === reached;
          return (
            <li key={s.key} className="flex items-center gap-2">
              <span
                className={`grid h-6 w-6 place-items-center rounded-full text-xs font-bold ${
                  done
                    ? "bg-emerald-500 text-white"
                    : current
                      ? status === "completed"
                        ? "bg-emerald-500 text-white"
                        : "bg-brand-600 text-white"
                      : "bg-white/10 text-slate-400"
                }`}
                aria-hidden
              >
                {done || (current && status === "completed") ? "✓" : i + 1}
              </span>
              <span className={current ? "font-semibold text-white" : "text-slate-400"}>
                {s.label}
                {current && <span className="sr-only"> (current)</span>}
              </span>
              {i < STEPS.length - 1 && <span className="hidden text-slate-600 sm:inline">—</span>}
            </li>
          );
        })}
        {failed && (
          <li className="flex items-center gap-2">
            <span className="grid h-6 w-6 place-items-center rounded-full bg-red-600 text-xs font-bold text-white">!</span>
            <span className="font-semibold text-red-300">Failed</span>
          </li>
        )}
      </ol>

      {running && (
        <div className="mt-4">
          <div className="mb-1 flex justify-between text-sm text-slate-300">
            <span aria-live="polite">{STAGE_LABELS[job.stage ?? ""] ?? job.stage ?? "Working"}…</span>
            <span className="tabular-nums">{progress}%</span>
          </div>
          <div
            className="h-2 overflow-hidden rounded-full bg-white/5"
            role="progressbar"
            aria-valuenow={progress}
            aria-valuemin={0}
            aria-valuemax={100}
          >
            <div className="h-full rounded-full bg-brand-600 transition-all" style={{ width: `${progress}%` }} />
          </div>
          <p className="hint">You can leave this page — processing continues in the background.</p>
        </div>
      )}

      {failed && job && (
        <div role="alert" className="mt-4 rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-200">
          <p className="font-semibold">{job.error_message ?? "Processing failed."}</p>
          <p className="mt-1 text-xs text-red-300">
            Error code: <code>{job.error_code}</code>
            {job.stage ? <> · stage: <code>{job.stage}</code></> : null}
          </p>
          {job.recoverable && onRetry && (
            <button className="btn-primary mt-3" onClick={onRetry} disabled={retrying} data-guide="retry-button">
              {retrying ? "Retrying…" : "Retry"}
            </button>
          )}
          {!job.recoverable && <p className="mt-2 text-xs">This error cannot be retried. Delete the video and upload it again.</p>}
        </div>
      )}

      {status === "uploaded" && !job && onRetry && (
        <div className="mt-4">
          <p className="text-sm text-slate-300">The video is uploaded but analysis has not started.</p>
          <button className="btn-primary mt-2" onClick={onRetry} disabled={retrying}>
            {retrying ? "Starting…" : "Start analysis"}
          </button>
        </div>
      )}

      {job && job.warnings.length > 0 && status === "completed" && (
        <ul className="mt-3 list-disc pl-5 text-sm text-amber-200">
          {job.warnings.map((w) => (
            <li key={w}>{w}</li>
          ))}
        </ul>
      )}
    </section>
  );
}
