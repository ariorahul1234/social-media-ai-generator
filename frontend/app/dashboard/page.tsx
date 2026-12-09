"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import AppShell from "@/components/AppShell";
import AuthedImage from "@/components/AuthedImage";
import HeroArt from "@/components/HeroArt";
import {
  ArrowRightIcon,
  BulbIcon,
  ChartIcon,
  CheckCircleIcon,
  EditIcon,
  HistoryIcon,
  LayersIcon,
  MoreIcon,
  PlayIcon,
  SparkIcon,
  TemplateIcon,
  UploadIcon,
  WandIcon,
} from "@/components/Icons";
import Sparkline from "@/components/Sparkline";
import StatusBadge from "@/components/StatusBadge";
import TemplateTile from "@/components/TemplateIcon";
import { api, errorMessage } from "@/lib/api";
import { relativeTime } from "@/lib/format";
import { TEMPLATES } from "@/lib/templates";
import type { ActivityItem, HistoryItem, Stats, User } from "@/lib/types";

const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);
const lastWeek = (xs: number[]) => sum(xs.slice(-7));

function StatCard(props: {
  icon: React.ReactNode;
  tint: string;
  value: string;
  label: string;
  sub: string;
  data: number[];
  color: string;
}) {
  return (
    <div className="card relative overflow-hidden p-5" data-guide="stat-card">
      <div className="flex items-center gap-3">
        <span className={`icon-tile h-11 w-11 flex-none ${props.tint}`}>{props.icon}</span>
        <div className="min-w-0">
          <p className="text-2xl font-bold leading-tight text-white">{props.value}</p>
          <p className="whitespace-nowrap text-sm text-slate-400">{props.label}</p>
        </div>
      </div>
      <div className="mt-2 flex items-end justify-between gap-2">
        <p className="truncate text-xs font-medium text-emerald-400">{props.sub}</p>
        <Sparkline data={props.data} color={props.color} className="h-9 w-24 flex-none" />
      </div>
    </div>
  );
}

function activityText(a: ActivityItem): { title: string; detail: string; dot: string } {
  const n = a.target_count === 1 ? "1 platform" : `${a.target_count} platforms`;
  if (a.state === "failed")
    return { title: "Processing failed", detail: `${a.video_title} · ${a.error_code ?? "error"}`, dot: "bg-red-400" };
  if (a.state === "queued" || a.state === "processing")
    return { title: "Processing…", detail: a.video_title, dot: "bg-sky-400" };
  if (a.job_type === "regenerate")
    return {
      title: a.field ? "Field regenerated" : "Draft regenerated",
      detail: `${a.video_title}${a.field ? ` · ${a.field.replace(/_/g, " ")}` : ""}`,
      dot: "bg-brand-400",
    };
  if (a.job_type === "generate")
    return { title: "More drafts generated", detail: `${a.video_title} · ${n}`, dot: "bg-brand-400" };
  return { title: "Drafts ready", detail: `${a.video_title} · ${n}`, dot: "bg-emerald-400" };
}

function RowMenu({ item, onDelete }: { item: HistoryItem; onDelete: () => void }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const close = (e: MouseEvent) => ref.current && !ref.current.contains(e.target as Node) && setOpen(false);
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);
  return (
    <div className="relative" ref={ref}>
      <button className="btn-ghost p-1.5" aria-label={`Actions for ${item.original_filename}`} aria-expanded={open} onClick={() => setOpen((v) => !v)}>
        <MoreIcon className="h-4 w-4" />
      </button>
      {open && (
        <div role="menu" className="card absolute right-0 z-10 mt-1 w-36 p-1">
          <Link role="menuitem" href={`/generations/${item.id}`} className="block rounded-lg px-3 py-2 text-sm hover:bg-white/5">
            Open
          </Link>
          <button role="menuitem" onClick={onDelete} className="block w-full rounded-lg px-3 py-2 text-left text-sm text-red-300 hover:bg-red-500/10">
            Delete
          </button>
        </div>
      )}
    </div>
  );
}

const STEPS = [
  { Icon: UploadIcon, title: "1. Upload video", hint: "MP4, MOV, WebM…" },
  { Icon: BulbIcon, title: "2. Add topic", hint: "Optional context, audience, tone" },
  { Icon: WandIcon, title: "3. Auto generate", hint: "Titles, tags, captions, hashtags" },
  { Icon: EditIcon, title: "4. Review & copy", hint: "Edit, copy — you post it" },
];

export default function DashboardPage() {
  const [user, setUser] = useState<User | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [recent, setRecent] = useState<HistoryItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    api.stats().then(setStats).catch((e) => setError(errorMessage(e)));
    api
      .history(1)
      .then((p) => setRecent(p.items.slice(0, 4)))
      .catch((e) => setError(errorMessage(e)));
  }, []);

  useEffect(() => {
    api.me().then(setUser).catch(() => undefined);
    load();
  }, [load]);

  const remove = async (item: HistoryItem) => {
    if (!window.confirm(`Permanently delete "${item.original_filename}", its analysis and all drafts? This cannot be undone.`)) return;
    try {
      await api.deleteVideo(item.id);
      load();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const name = user?.email.split("@")[0];
  const latestDone = recent?.find((r) => r.status === "completed");
  const s = stats;

  return (
    <AppShell>
      {/* Hero */}
      <section className="relative overflow-hidden rounded-3xl border border-white/[0.07] bg-gradient-to-r from-ink-900 via-ink-850 to-brand-900/60 px-6 py-8 sm:px-10">
        <div className="relative z-10 max-w-xl">
          <h1 className="text-3xl font-extrabold tracking-tight text-white sm:text-4xl">
            Welcome back{name ? `, ${name}` : ""}! <span aria-hidden>👋</span>
          </h1>
          <p className="mt-2 text-base text-slate-300 sm:text-lg">
            Turn every video into ready-to-post drafts and save hours of work.
          </p>
        </div>
        <HeroArt className="pointer-events-none absolute -right-4 top-1/2 hidden h-[190px] -translate-y-1/2 md:block lg:right-6" />
      </section>

      {error && <p role="alert" className="mt-4 rounded-xl bg-red-500/10 p-3 text-sm text-red-300">{error}</p>}

      {/* Stats */}
      <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4" data-guide="stats">
        <StatCard
          icon={<PlayIcon className="h-5 w-5 text-white" />}
          tint="bg-brand-600/80"
          value={s ? String(s.total_videos) : "—"}
          label="Videos analysed"
          sub={s ? `+${lastWeek(s.videos_per_day)} this week` : " "}
          data={s?.videos_per_day ?? []}
          color="#a78bfa"
        />
        <StatCard
          icon={<LayersIcon className="h-5 w-5 text-white" />}
          tint="bg-amber-500/80"
          value={s ? String(s.total_drafts) : "—"}
          label="Drafts generated"
          sub={s ? `+${lastWeek(s.drafts_per_day)} this week` : " "}
          data={s?.drafts_per_day ?? []}
          color="#f59e0b"
        />
        <StatCard
          icon={<CheckCircleIcon className="h-5 w-5 text-white" />}
          tint="bg-emerald-500/80"
          value={s?.success_rate != null ? `${s.success_rate}%` : "—"}
          label="Processing success"
          sub={s ? `${s.completed_videos} completed · ${s.failed_videos} failed` : " "}
          data={s?.jobs_per_day ?? []}
          color="#34d399"
        />
        <StatCard
          icon={<ChartIcon className="h-5 w-5 text-white" />}
          tint="bg-blue-500/80"
          value={s ? `${s.jobs_last_24h}/${s.daily_job_quota || "∞"}` : "—"}
          label="AI jobs (last 24 h)"
          sub={s ? `${s.edited_drafts} drafts edited by you` : " "}
          data={s?.jobs_per_day ?? []}
          color="#60a5fa"
        />
      </div>

      {/* Workflow + quick actions */}
      <div className="mt-6 grid gap-6 xl:grid-cols-3">
        <section className="card p-6 xl:col-span-2" aria-labelledby="wf-title" data-guide="workflow">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="flex items-start gap-3">
              <SparkIcon className="mt-0.5 h-6 w-6 text-amber-400" />
              <div>
                <h2 id="wf-title" className="text-lg font-semibold text-white">Content Workflow</h2>
                <p className="text-sm text-slate-400">Turn one video into a complete, platform-ready copy package.</p>
              </div>
            </div>
            <Link href="/upload" className="btn-primary" data-guide="new-generation">
              + New Project
            </Link>
          </div>
          <div className="mt-6 grid gap-6 2xl:grid-cols-[1fr_260px] 2xl:items-center">
            <ol className="grid grid-cols-2 gap-6 sm:grid-cols-4">
              {STEPS.map(({ Icon, title, hint }, i) => (
                <li key={title} className="relative text-center">
                  {i < STEPS.length - 1 && (
                    <span aria-hidden className="absolute left-[calc(50%+34px)] right-[calc(-50%+34px)] top-7 hidden h-px bg-gradient-to-r from-brand-500/60 to-brand-500/10 sm:block" />
                  )}
                  <span className="icon-tile mx-auto h-14 w-14 bg-brand-500/20 text-brand-300 ring-1 ring-brand-500/40">
                    <Icon className="h-6 w-6" />
                  </span>
                  <p className="mt-3 text-sm font-semibold text-white">{title}</p>
                  <p className="text-xs text-slate-400">{hint}</p>
                </li>
              ))}
            </ol>
            <div className="hidden overflow-hidden rounded-2xl border border-white/10 bg-ink-950/60 2xl:block">
              {latestDone?.has_thumbnail ? (
                <Link href={`/generations/${latestDone.id}`}>
                  <AuthedImage path={`/api/v1/videos/${latestDone.id}/thumbnail`} alt="" className="aspect-video w-full object-cover" />
                  <p className="flex items-center justify-center gap-2 py-2.5 text-sm font-semibold text-emerald-400">
                    <CheckCircleIcon className="h-4 w-4" /> Drafts ready!
                  </p>
                </Link>
              ) : (
                <div className="grid aspect-video place-items-center px-4 text-center text-sm text-slate-500">
                  Your latest finished video will appear here.
                </div>
              )}
            </div>
          </div>
        </section>

        <section className="card p-6" aria-labelledby="qa-title" data-guide="quick-actions">
          <h2 id="qa-title" className="flex items-center gap-2 text-lg font-semibold text-white">
            <SparkIcon className="h-5 w-5 text-brand-400" /> Quick Actions
          </h2>
          <div className="mt-4 flex flex-col gap-3">
            <Link href="/upload" className="btn-primary justify-start py-3">
              <PlayIcon className="h-4 w-4" /> Generate Content
            </Link>
            <Link href="/templates" className="btn-secondary justify-start py-3">
              <TemplateIcon className="h-4 w-4" /> Use a Template
            </Link>
            <Link
              href={latestDone ? `/generations/${latestDone.id}` : "/history"}
              className="btn-secondary justify-start py-3"
            >
              <EditIcon className="h-4 w-4" /> Open Latest Drafts
            </Link>
            <Link href="/history" className="btn-secondary justify-start py-3">
              <HistoryIcon className="h-4 w-4" /> View History
            </Link>
          </div>
        </section>
      </div>

      {/* Recent, templates, activity */}
      <div className="mt-6 grid gap-6 xl:grid-cols-12">
        <section className="card p-6 xl:col-span-5" aria-labelledby="rc-title" data-guide="recent">
          <div className="flex items-center justify-between">
            <h2 id="rc-title" className="text-lg font-semibold text-white">Recent Content</h2>
            <Link href="/history" className="flex items-center gap-1 text-sm text-slate-300 hover:text-white">
              View All <ArrowRightIcon className="h-4 w-4" />
            </Link>
          </div>
          {recent && recent.length === 0 && (
            <div className="mt-6 text-center">
              <p className="text-sm text-slate-400">No content yet.</p>
              <Link href="/upload" className="btn-primary mt-3">Upload your first video</Link>
            </div>
          )}
          <ul className="mt-4 divide-y divide-white/5">
            {recent?.map((item) => (
              <li key={item.id} className="flex items-center gap-3 py-3">
                <Link href={`/generations/${item.id}`} className="flex min-w-0 flex-1 items-center gap-3">
                  {item.has_thumbnail ? (
                    <AuthedImage path={`/api/v1/videos/${item.id}/thumbnail`} alt="" className="h-12 w-20 flex-none rounded-lg object-cover" />
                  ) : (
                    <span className="h-12 w-20 flex-none rounded-lg bg-white/5" />
                  )}
                  <span className="min-w-0">
                    <span className="line-clamp-2 text-sm font-medium text-slate-100">{item.topic || item.original_filename}</span>
                    <span className="block text-xs text-slate-500">{relativeTime(item.created_at)}</span>
                  </span>
                </Link>
                <StatusBadge status={item.status} />
                <RowMenu item={item} onDelete={() => remove(item)} />
              </li>
            ))}
          </ul>
        </section>

        <section className="card p-6 xl:col-span-4" aria-labelledby="pt-title" data-guide="popular-templates">
          <div className="flex items-center justify-between">
            <h2 id="pt-title" className="flex items-center gap-2 text-lg font-semibold text-white">
              <span aria-hidden className="text-amber-400">☆</span> Popular Templates
            </h2>
            <Link href="/templates" className="text-sm text-slate-300 hover:text-white">All</Link>
          </div>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            {TEMPLATES.filter((t) => t.popular).map((t) => (
              <div key={t.key} className="flex flex-col items-center rounded-2xl border border-white/[0.07] bg-white/[0.03] p-4 text-center">
                <TemplateTile icon={t.icon} />
                <p className="mt-3 text-sm font-semibold text-white">{t.name}</p>
                <p className="mb-4 mt-1 line-clamp-3 text-xs text-slate-400">{t.summary}</p>
                <Link href={`/upload?template=${t.key}`} className="btn-primary mt-auto w-full whitespace-nowrap px-2 py-1.5 text-xs">
                  Use Template
                </Link>
              </div>
            ))}
          </div>
        </section>

        <section className="card p-6 xl:col-span-3" aria-labelledby="af-title" data-guide="activity">
          <h2 id="af-title" className="flex items-center gap-2 text-lg font-semibold text-white">
            <HistoryIcon className="h-5 w-5 text-slate-300" /> Activity Feed
          </h2>
          {s && s.activity.length === 0 && <p className="mt-4 text-sm text-slate-400">No activity yet.</p>}
          <ul className="mt-4 space-y-4">
            {s?.activity.slice(0, 5).map((a) => {
              const t = activityText(a);
              return (
                <li key={a.job_id}>
                  <Link href={`/generations/${a.video_id}`} className="flex gap-3">
                    <span className={`mt-1.5 h-2.5 w-2.5 flex-none rounded-full ${t.dot}`} aria-hidden />
                    <span className="min-w-0 flex-1">
                      <span className="flex justify-between gap-2">
                        <span className="text-sm font-medium text-slate-100">{t.title}</span>
                        <span className="flex-none text-xs text-slate-500">{relativeTime(a.at)}</span>
                      </span>
                      <span className="block truncate text-xs text-slate-400">{t.detail}</span>
                    </span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </section>
      </div>
    </AppShell>
  );
}
