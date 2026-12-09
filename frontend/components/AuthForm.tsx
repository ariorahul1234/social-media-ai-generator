"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import HeroArt from "./HeroArt";
import { LogoMark } from "./Icons";
import { api, errorMessage } from "@/lib/api";
import { setToken } from "@/lib/auth";
import { APP_NAME, APP_TAGLINE } from "@/lib/brand";

export default function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const params = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [demo, setDemo] = useState(false);
  const isLogin = mode === "login";

  useEffect(() => {
    api
      .health()
      .then((h) => setDemo(!!h.demo_login))
      .catch(() => undefined);
  }, []);

  const signIn = async (mail: string, pass: string, useLogin: boolean) => {
    setBusy(true);
    setError(null);
    try {
      const res = useLogin ? await api.login(mail, pass) : await api.register(mail, pass);
      setToken(res.access_token);
      const next = params.get("next");
      router.replace(next && next.startsWith("/") && !next.startsWith("//") ? next : "/dashboard");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  // In demo mode the login endpoint accepts anything, so the register page signs in too.
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    signIn(email, password, isLogin || demo);
  };
  const enterDemo = () => signIn("demo@example.com", "demo", true);

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="relative hidden overflow-hidden border-r border-white/[0.06] bg-gradient-to-br from-ink-900 via-ink-850 to-brand-900/70 p-12 lg:flex lg:flex-col">
        <div className="flex items-center gap-3">
          <LogoMark className="h-10 w-10" />
          <span>
            <span className="block text-xl font-bold text-white">{APP_NAME}</span>
            <span className="block text-sm text-slate-400">{APP_TAGLINE}</span>
          </span>
        </div>
        <div className="my-auto">
          <HeroArt className="w-full max-w-md" />
          <h2 className="mt-8 text-3xl font-extrabold text-white">Upload once. Post everywhere — your way.</h2>
          <p className="mt-3 max-w-md text-slate-300">
            AI watches and listens to your video, then drafts titles, captions, tags and hashtags for YouTube,
            Instagram, TikTok and Facebook. You review, copy and publish.
          </p>
        </div>
      </div>

      <div className="grid place-items-center px-4 py-10">
        <form onSubmit={submit} className="card w-full max-w-sm space-y-4 p-7" aria-label={isLogin ? "Sign in" : "Create account"}>
          <div className="flex items-center gap-3 lg:hidden">
            <LogoMark />
            <span className="text-lg font-bold text-white">{APP_NAME}</span>
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">{isLogin ? "Welcome back" : "Create your account"}</h1>
            <p className="text-sm text-slate-400">{isLogin ? "Sign in to continue." : "It takes ten seconds."}</p>
          </div>
          {demo && (
            <div role="status" className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-sm text-emerald-200">
              <strong>Demo mode:</strong> type any email (or just a name) and any password — it signs you in. The same
              name always opens the same workspace.
            </div>
          )}
          {demo && (
            <button type="button" onClick={enterDemo} disabled={busy} className="btn-secondary w-full py-2.5" data-testid="enter-demo">
              ▶ Enter demo (no typing)
            </button>
          )}
          <div>
            <label htmlFor="email" className="label">
              {demo ? "Email or any name" : "Email"}
            </label>
            <input
              id="email"
              type={demo ? "text" : "email"}
              className="input"
              autoComplete="email"
              placeholder={demo ? "e.g. aritra@test.com or just aritra" : undefined}
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <div>
            <label htmlFor="password" className="label">
              Password
            </label>
            <input
              id="password"
              type="password"
              className="input"
              autoComplete={isLogin ? "current-password" : "new-password"}
              minLength={isLogin || demo ? 1 : 8}
              placeholder={demo ? "anything" : undefined}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            {!isLogin && !demo && <p className="hint">At least 8 characters.</p>}
          </div>
          {error && (
            <p role="alert" className="rounded-xl bg-red-500/10 p-2 text-sm text-red-300">
              {error}
            </p>
          )}
          <button type="submit" className="btn-primary w-full py-2.5" disabled={busy}>
            {busy ? "Please wait…" : isLogin ? "Sign in" : "Create account"}
          </button>
          <p className="text-center text-sm text-slate-300">
            {isLogin ? (
              <>
                No account?{" "}
                <Link href="/register" className="font-medium text-brand-300 hover:underline">
                  Create one
                </Link>
              </>
            ) : (
              <>
                Already registered?{" "}
                <Link href="/login" className="font-medium text-brand-300 hover:underline">
                  Sign in
                </Link>
              </>
            )}
          </p>
        </form>
      </div>
    </div>
  );
}
