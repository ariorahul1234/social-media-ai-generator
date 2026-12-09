"use client";

import Link from "next/link";
import AppShell from "@/components/AppShell";
import TemplateTile from "@/components/TemplateIcon";
import { TARGET_LABELS } from "@/lib/format";
import { TEMPLATES } from "@/lib/templates";
import { targetsFor } from "@/lib/targets";

export default function TemplatesPage() {
  return (
    <AppShell>
      <h1 className="text-2xl font-bold text-white">Templates</h1>
      <p className="text-sm text-slate-400">
        A template pre-fills the platforms, YouTube format, tone and a context hint on the upload form. Your video is
        still analysed as usual — you can change anything before starting.
      </p>
      <ul className="mt-6 grid gap-5 sm:grid-cols-2 xl:grid-cols-3" data-guide="templates-grid">
        {TEMPLATES.map((t) => (
          <li key={t.key} className="card flex flex-col p-5">
            <div className="flex items-center gap-4">
              <TemplateTile icon={t.icon} />
              <div>
                <h2 className="font-semibold text-white">
                  {t.name}
                  {t.popular && <span className="ml-2 rounded-full bg-amber-500/15 px-2 py-0.5 text-[10px] font-semibold text-amber-300">Popular</span>}
                </h2>
                <p className="text-xs text-slate-400">{t.summary}</p>
              </div>
            </div>
            <dl className="mb-5 mt-4 space-y-1.5 text-xs">
              <div className="flex gap-2">
                <dt className="w-16 flex-none text-slate-500">Drafts</dt>
                <dd className="text-slate-200">{targetsFor(t.platforms, t.youtube_formats).map((k) => TARGET_LABELS[k]).join(" · ")}</dd>
              </div>
              <div className="flex gap-2">
                <dt className="w-16 flex-none text-slate-500">Tone</dt>
                <dd className="capitalize text-slate-200">{t.tone}</dd>
              </div>
              <div className="flex gap-2">
                <dt className="w-16 flex-none text-slate-500">Context</dt>
                <dd className="text-slate-300">{t.context}</dd>
              </div>
            </dl>
            <Link href={`/upload?template=${t.key}`} className="btn-primary mt-auto">

              Use Template
            </Link>
          </li>
        ))}
      </ul>
    </AppShell>
  );
}
