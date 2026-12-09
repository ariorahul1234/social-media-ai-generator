"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import {
  ChevronDownIcon,
  GearIcon,
  HistoryIcon,
  HomeIcon,
  LogoMark,
  LogoutIcon,
  MenuIcon,
  SearchIcon,
  SparkIcon,
  TemplateIcon,
} from "./Icons";
import { api } from "@/lib/api";
import { getToken, onAuthChange, setToken } from "@/lib/auth";
import { APP_NAME, APP_TAGLINE } from "@/lib/brand";
import type { Health, Usage, User } from "@/lib/types";

const NAV = [
  { href: "/dashboard", label: "Dashboard", Icon: HomeIcon },
  { href: "/upload", label: "New Generation", Icon: SparkIcon },
  { href: "/templates", label: "Templates", Icon: TemplateIcon },
  { href: "/history", label: "History", Icon: HistoryIcon },
  { href: "/settings", label: "Settings", Icon: GearIcon },
];

/** Authenticated page frame: sidebar, top bar, auth guard and provider-mode banner. */
export default function AppShell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [health, setHealth] = useState<Health | null>(null);
  const [usage, setUsage] = useState<Usage | null>(null);
  const [navOpen, setNavOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [q, setQ] = useState("");
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const check = () => {
      if (!getToken()) router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    };
    check();
    const off = onAuthChange(check);
    api.me().then(setUser).catch(() => undefined);
    api.health().then(setHealth).catch(() => undefined);
    api.usage().then(setUsage).catch(() => undefined);
    return () => {
      off();
    };
  }, [router, pathname]);

  useEffect(() => {
    const close = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) setMenuOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  const signOut = () => {
    setToken(null);
    router.replace("/login");
  };

  const initial = (user?.email ?? "?").charAt(0).toUpperCase();
  const usedPct = usage && usage.daily_job_quota > 0 ? Math.min(100, (100 * usage.jobs_last_24h) / usage.daily_job_quota) : 0;

  const sidebar = (
    <div className="flex h-full flex-col gap-6 p-5">
      <Link href="/dashboard" className="flex items-center gap-3" onClick={() => setNavOpen(false)}>
        <LogoMark />
        <span>
          <span className="block text-lg font-bold leading-tight text-white">{APP_NAME}</span>
          <span className="block text-xs text-slate-400">{APP_TAGLINE}</span>
        </span>
      </Link>

      <nav aria-label="Main" data-guide="main-nav" className="flex flex-col gap-1">
        {NAV.map(({ href, label, Icon }) => {
          const active = pathname === href || pathname.startsWith(href + "/");
          return (
            <Link
              key={href}
              href={href}
              onClick={() => setNavOpen(false)}
              aria-current={active ? "page" : undefined}
              className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                active
                  ? "bg-gradient-to-r from-brand-600/90 to-brand-500/60 text-white shadow-glow"
                  : "text-slate-300 hover:bg-white/5 hover:text-white"
              }`}
            >
              <Icon className="h-5 w-5" />
              {label}
            </Link>
          );
        })}
      </nav>

      <div className="mt-auto space-y-4">
        {usage && (
          <div className="rounded-2xl border border-white/[0.07] bg-white/[0.03] p-4">
            <p className="text-xs font-medium text-slate-300">AI jobs today</p>
            <p className="mt-1 text-sm font-semibold text-white">
              {usage.jobs_last_24h} / {usage.daily_job_quota || "∞"}
            </p>
            <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-white/10">
              <div className="h-full rounded-full bg-gradient-to-r from-brand-500 to-fuchsia-500" style={{ width: `${usedPct}%` }} />
            </div>
          </div>
        )}
        <div className="relative overflow-hidden rounded-2xl border border-brand-500/30 bg-gradient-to-br from-brand-700/60 via-ink-850 to-ink-900 p-4 text-center">
          <div aria-hidden className="pointer-events-none absolute -right-6 -top-6 h-20 w-20 rounded-full bg-fuchsia-500/30 blur-2xl" />
          <p className="text-sm font-semibold text-white">Next video ready?</p>
          <p className="mt-1 text-xs text-slate-300">Drafts in minutes. You stay in control of posting.</p>
          <Link href="/upload" className="btn-primary mt-3 w-full" onClick={() => setNavOpen(false)}>
            New generation →
          </Link>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen lg:pl-64">
      {/* Sidebar (desktop) */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-white/[0.06] bg-ink-900/95 lg:block">
        {sidebar}
      </aside>
      {/* Sidebar (mobile drawer) */}
      {navOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button aria-label="Close menu" className="absolute inset-0 bg-black/60" onClick={() => setNavOpen(false)} />
          <aside className="absolute inset-y-0 left-0 w-72 border-r border-white/10 bg-ink-900">{sidebar}</aside>
        </div>
      )}

      <header className="sticky top-0 z-20 border-b border-white/[0.06] bg-ink-950/80 backdrop-blur">
        <div className="flex items-center gap-3 px-4 py-3 sm:px-6">
          <button className="btn-ghost lg:hidden" aria-label="Open menu" onClick={() => setNavOpen(true)}>
            <MenuIcon />
          </button>
          <form
            role="search"
            className="relative max-w-xl flex-1"
            onSubmit={(e) => {
              e.preventDefault();
              router.push(`/history${q.trim() ? `?q=${encodeURIComponent(q.trim())}` : ""}`);
            }}
          >
            <SearchIcon className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <label htmlFor="global-search" className="sr-only">
              Search your generations
            </label>
            <input
              id="global-search"
              className="w-full rounded-full border border-white/10 bg-white/[0.04] py-2.5 pl-10 pr-4 text-sm text-slate-100 placeholder:text-slate-500 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/30"
              placeholder="Search your generations…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </form>
          <div className="relative ml-auto" ref={menuRef}>
            <button
              className="flex items-center gap-2 rounded-full p-1 pr-2 hover:bg-white/5"
              aria-haspopup="menu"
              aria-expanded={menuOpen}
              onClick={() => setMenuOpen((v) => !v)}
            >
              <span className="grid h-9 w-9 place-items-center rounded-full bg-gradient-to-br from-brand-500 to-fuchsia-500 text-sm font-bold text-white ring-2 ring-brand-400/40">
                {initial}
              </span>
              <ChevronDownIcon className="h-4 w-4 text-slate-400" />
              <span className="sr-only">Account menu</span>
            </button>
            {menuOpen && (
              <div role="menu" className="card absolute right-0 mt-2 w-60 p-2">
                <p className="truncate px-3 py-2 text-xs text-slate-400">{user?.email}</p>
                <Link role="menuitem" href="/settings" className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm hover:bg-white/5">
                  <GearIcon className="h-4 w-4" /> Settings
                </Link>
                <button role="menuitem" onClick={signOut} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm hover:bg-white/5">
                  <LogoutIcon className="h-4 w-4" /> Sign out
                </button>
              </div>
            )}
          </div>
        </div>
        {health?.ai_provider === "mock" && (
          <div role="status" data-guide="mock-banner" className="border-t border-amber-500/20 bg-amber-500/10">
            <p className="px-4 py-2 text-xs text-amber-200 sm:px-6">
              <strong>Mock mode:</strong> no OpenAI API key is configured, so speech and visuals are not analysed and
              drafts are templates built from your topic. Set <code>AI_PROVIDER=openai</code> and{" "}
              <code>OPENAI_API_KEY</code> on the backend for real AI analysis.
            </p>
          </div>
        )}
        {health && health.ffmpeg !== "ok" && (
          <div role="alert" className="border-t border-red-500/30 bg-red-500/10">
            <p className="px-4 py-2 text-xs text-red-200 sm:px-6">
              FFmpeg is not installed on the server — uploads will fail until it is installed.
            </p>
          </div>
        )}
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">{children}</main>
      <footer className="mx-auto max-w-7xl px-4 pb-8 text-xs text-slate-500 sm:px-6">
        Drafts only — this app never posts to your social accounts. Review all content before publishing. No ranking,
        reach or engagement outcome is guaranteed.
      </footer>
    </div>
  );
}
