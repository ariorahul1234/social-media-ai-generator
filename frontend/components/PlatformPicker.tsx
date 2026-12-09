"use client";

import type { Platform, YouTubeFormat } from "@/lib/types";

const PLATFORMS: { key: Platform; label: string; hint: string }[] = [
  { key: "youtube", label: "YouTube", hint: "Title, description, keywords, tags, hashtags" },
  { key: "instagram", label: "Instagram Reels", hint: "Hook, caption, hashtags, CTA, cover text" },
  { key: "tiktok", label: "TikTok", hint: "Hook, caption, hashtags, search keywords, CTA" },
  { key: "facebook", label: "Facebook Reels", hint: "Opening line, caption, hashtags, CTA" },
];

interface Props {
  platforms: Platform[];
  youtubeFormats: YouTubeFormat[];
  onChange: (platforms: Platform[], youtubeFormats: YouTubeFormat[]) => void;
  disabledTargets?: string[];
}

export default function PlatformPicker({ platforms, youtubeFormats, onChange, disabledTargets = [] }: Props) {
  const toggle = (p: Platform) =>
    onChange(platforms.includes(p) ? platforms.filter((x) => x !== p) : [...platforms, p], youtubeFormats);
  const toggleFormat = (f: YouTubeFormat) =>
    onChange(platforms, youtubeFormats.includes(f) ? youtubeFormats.filter((x) => x !== f) : [...youtubeFormats, f]);

  return (
    <fieldset data-guide="platform-picker">
      <legend className="label">Platforms</legend>
      <div className="grid gap-2 sm:grid-cols-2">
        {PLATFORMS.map((p) => {
          const disabled =
            p.key === "youtube"
              ? disabledTargets.includes("youtube:shorts") && disabledTargets.includes("youtube:long_form")
              : disabledTargets.some((t) => t.startsWith(p.key + ":"));
          return (
            <label
              key={p.key}
              className={`flex cursor-pointer items-start gap-3 rounded-lg border p-3 ${
                platforms.includes(p.key) ? "border-brand-500 bg-brand-500/15" : "border-white/10 bg-ink-900"
              } ${disabled ? "cursor-not-allowed opacity-50" : ""}`}
            >
              <input
                type="checkbox"
                className="mt-1 h-4 w-4 accent-brand-600"
                checked={platforms.includes(p.key)}
                aria-label={p.label}
                disabled={disabled}
                onChange={() => toggle(p.key)}
              />
              <span>
                <span className="block text-sm font-medium">{p.label}</span>
                <span className="block text-xs text-slate-400">{p.hint}</span>
              </span>
            </label>
          );
        })}
      </div>
      {platforms.includes("youtube") && (
        <div className="mt-3 rounded-lg border border-white/10 bg-ink-900 p-3" data-guide="youtube-format">
          <p className="text-sm font-medium">YouTube format</p>
          <div className="mt-2 flex flex-wrap gap-4">
            {(
              [
                ["shorts", "Shorts (vertical, under 3 min)"],
                ["long_form", "Long-form (standard video)"],
              ] as [YouTubeFormat, string][]
            ).map(([f, label]) => (
              <label key={f} className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  className="h-4 w-4 accent-brand-600"
                  checked={youtubeFormats.includes(f)}
                  disabled={disabledTargets.includes(`youtube:${f}`)}
                  onChange={() => toggleFormat(f)}
                />
                {label}
              </label>
            ))}
          </div>
          {youtubeFormats.length === 0 && <p className="hint text-red-400">Choose at least one YouTube format.</p>}
        </div>
      )}
    </fieldset>
  );
}
