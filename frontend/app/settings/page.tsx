"use client";

import { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import PlatformPicker from "@/components/PlatformPicker";
import { api, errorMessage } from "@/lib/api";
import { LANGUAGES, TONES } from "@/lib/format";
import type { Health, UserSettings } from "@/lib/types";

export default function SettingsPage() {
  const [s, setS] = useState<UserSettings | null>(null);
  const [health, setHealth] = useState<Health | null>(null);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.getSettings().then(setS).catch((e) => setMsg({ ok: false, text: errorMessage(e) }));
    api.health().then(setHealth).catch(() => undefined);
  }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!s) return;
    setBusy(true);
    try {
      setS(await api.saveSettings(s));
      setMsg({ ok: true, text: "Defaults saved." });
    } catch (err) {
      setMsg({ ok: false, text: errorMessage(err) });
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppShell>
      <h1 className="text-2xl font-semibold">Settings</h1>
      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <form onSubmit={save} className="card space-y-4 p-5 lg:col-span-2">
          <h2 className="font-semibold">Default generation options</h2>
          <p className="text-sm text-slate-400">Pre-filled on every new upload. You can still change them per video.</p>
          {s && (
            <>
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="lang" className="label">Output language</label>
                  <select id="lang" className="input" value={s.default_language}
                    onChange={(e) => setS({ ...s, default_language: e.target.value })}>
                    {LANGUAGES.map((l) => (
                      <option key={l} value={l}>{l === "auto" ? "Auto (match the video)" : l}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="tone" className="label">Tone</label>
                  <select id="tone" className="input" value={s.default_tone}
                    onChange={(e) => setS({ ...s, default_tone: e.target.value })}>
                    {TONES.map((t) => (
                      <option key={t} value={t}>{t[0].toUpperCase() + t.slice(1)}</option>
                    ))}
                  </select>
                </div>
              </div>
              <div>
                <label htmlFor="aud" className="label">Default target audience</label>
                <input id="aud" className="input" maxLength={300} value={s.default_audience}
                  onChange={(e) => setS({ ...s, default_audience: e.target.value })} />
              </div>
              <PlatformPicker
                platforms={s.default_platforms}
                youtubeFormats={s.default_youtube_formats}
                onChange={(p, f) => setS({ ...s, default_platforms: p, default_youtube_formats: f })}
              />
              {msg && (
                <p role={msg.ok ? "status" : "alert"} className={`text-sm ${msg.ok ? "text-emerald-300" : "text-red-300"}`}>
                  {msg.text}
                </p>
              )}
              <button className="btn-primary" disabled={busy || s.default_platforms.length === 0}>
                {busy ? "Saving…" : "Save defaults"}
              </button>
            </>
          )}
        </form>

        <section className="card p-5 text-sm">
          <h2 className="font-semibold">Server status</h2>
          {health ? (
            <dl className="mt-3 space-y-2">
              {[
                ["AI provider", health.ai_provider === "openai" ? "OpenAI (real analysis)" : "Mock (no API key)"],
                ["FFmpeg", health.ffmpeg],
                ["Database", health.database],
                ["Background jobs", health.task_backend],
                ["Storage", health.storage_backend],
                ["Max upload", `${health.limits.max_upload_mb} MB`],
                ["Max duration", `${Math.round(health.limits.max_duration_seconds / 60)} min`],
                ["Version", health.version],
              ].map(([k, v]) => (
                <div key={k} className="flex justify-between gap-2">
                  <dt className="text-slate-400">{k}</dt>
                  <dd className="font-medium">{v}</dd>
                </div>
              ))}
            </dl>
          ) : (
            <p className="mt-2 text-slate-400">Loading…</p>
          )}
          <p className="mt-4 text-xs text-slate-400">
            API keys are configured on the server only and are never shown in the browser.
          </p>
        </section>
      </div>
    </AppShell>
  );
}
