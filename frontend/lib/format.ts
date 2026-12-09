import type { Content, ContentValue, FieldSpec, JobState, VideoStatus } from "./types";

/** Text placed on the clipboard for a single field. */
export function fieldToText(value: ContentValue, kind: FieldSpec["kind"]): string {
  if (value == null) return "";
  if (Array.isArray(value)) return kind === "hashtags" ? value.join(" ") : value.join(", ");
  return value;
}

/** Text placed on the clipboard by "Copy all" — skips empty fields and internal notes. */
export function contentToText(label: string, content: Content, fields: FieldSpec[]): string {
  const parts = [label.toUpperCase()];
  for (const f of fields) {
    if (f.name === "notes") continue;
    const text = fieldToText(content[f.name] ?? null, f.kind).trim();
    if (text) parts.push(`${f.label}:\n${text}`);
  }
  return parts.join("\n\n");
}

/** Parse an editor value back to the field's type. */
export function textToField(text: string, kind: FieldSpec["kind"]): ContentValue {
  if (kind === "list") {
    return text
      .split(/[,\n]/)
      .map((s) => s.trim())
      .filter(Boolean);
  }
  if (kind === "hashtags") {
    const parts = /[,\n]/.test(text) ? text.split(/[,\n]/) : text.split(/\s+/);
    return parts.map((s) => s.trim()).filter(Boolean);
  }
  return text;
}

export const STATUS_LABELS: Record<VideoStatus, string> = {
  uploaded: "Uploaded",
  queued: "Queued",
  processing: "Processing",
  analyzed: "Analyzed",
  generating: "Generating",
  completed: "Completed",
  failed: "Failed",
};

export const STAGE_LABELS: Record<string, string> = {
  queued: "Waiting for a worker",
  preprocessing: "Reading the video",
  sampling_frames: "Sampling video frames",
  transcribing: "Transcribing speech",
  analyzing_visuals: "Analysing visuals",
  building_brief: "Building the content brief",
  analyzed: "Analysis complete",
  generating: "Writing platform drafts",
  done: "Done",
};

export function isActive(status: VideoStatus | JobState | undefined | null): boolean {
  return ["queued", "processing", "analyzed", "generating"].includes(status ?? "");
}

export function formatDuration(seconds: number | null | undefined): string {
  if (seconds == null) return "—";
  const s = Math.round(seconds);
  const m = Math.floor(s / 60);
  return m ? `${m}:${String(s % 60).padStart(2, "0")}` : `${s}s`;
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

/** "just now", "5m ago", "2h ago", "3d ago", then a date. */
export function relativeTime(iso: string, now: number = Date.now()): string {
  const diff = Math.max(0, Math.round((now - new Date(iso).getTime()) / 1000));
  if (diff < 45) return "just now";
  if (diff < 3600) return `${Math.round(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.round(diff / 3600)}h ago`;
  if (diff < 86400 * 7) return `${Math.round(diff / 86400)}d ago`;
  return new Date(iso).toLocaleDateString(undefined, { dateStyle: "medium" });
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

export const TARGET_LABELS: Record<string, string> = {
  "youtube:shorts": "YouTube Shorts",
  "youtube:long_form": "YouTube (long-form)",
  "instagram:reels": "Instagram Reels",
  "tiktok:video": "TikTok",
  "facebook:reels": "Facebook Reels",
};

export const LANGUAGES = [
  "auto",
  "English",
  "Spanish",
  "Portuguese",
  "French",
  "German",
  "Italian",
  "Hindi",
  "Bengali",
  "Indonesian",
  "Japanese",
  "Korean",
  "Arabic",
];

export const TONES = ["friendly", "professional", "energetic", "educational", "humorous", "inspirational", "casual"];
