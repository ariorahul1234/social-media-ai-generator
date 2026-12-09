import { STATUS_LABELS } from "@/lib/format";
import type { VideoStatus } from "@/lib/types";

const STYLES: Record<VideoStatus, string> = {
  uploaded: "bg-white/5 text-slate-200",
  queued: "bg-sky-500/15 text-sky-300",
  processing: "bg-indigo-500/15 text-indigo-300",
  analyzed: "bg-violet-500/15 text-violet-300",
  generating: "bg-indigo-500/15 text-indigo-300",
  completed: "bg-emerald-500/15 text-emerald-300",
  failed: "bg-red-500/15 text-red-200",
};

export default function StatusBadge({ status }: { status: VideoStatus }) {
  return (
    <span
      data-testid="status-badge"
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${STYLES[status] ?? STYLES.uploaded}`}
    >
      {STATUS_LABELS[status] ?? status}
    </span>
  );
}
