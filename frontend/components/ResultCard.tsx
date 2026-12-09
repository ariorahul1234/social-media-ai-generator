"use client";

import { useMemo, useState } from "react";
import CopyButton from "./CopyButton";
import FieldEditor from "./FieldEditor";
import { api, errorMessage } from "@/lib/api";
import { contentToText } from "@/lib/format";
import type { Content, ContentValue, Result, TargetSpec } from "@/lib/types";

interface Props {
  result: Result;
  spec: TargetSpec;
  onUpdated: (r: Result) => void;
}

function sameValue(a: ContentValue | undefined, b: ContentValue | undefined) {
  return JSON.stringify(a ?? null) === JSON.stringify(b ?? null);
}

/** Editable draft for one platform: fields, save/discard, copy-all, regenerate. */
export default function ResultCard({ result, spec, onUpdated }: Props) {
  const [draft, setDraft] = useState<Content>(result.content);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [instructions, setInstructions] = useState("");
  const [editorKey, setEditorKey] = useState(0);

  const editable = spec.fields.filter((f) => f.name !== "notes");
  const notes = (result.content.notes as string[] | null) ?? [];
  const changed = useMemo(
    () =>
      Object.fromEntries(editable.filter((f) => !sameValue(draft[f.name], result.content[f.name])).map((f) => [f.name, draft[f.name]])),
    [draft, result.content, editable],
  );
  const dirty = Object.keys(changed).length > 0;

  const apply = (r: Result) => {
    setDraft(r.content);
    setEditorKey((k) => k + 1); // re-initialise editors from the saved content
    onUpdated(r);
  };

  const run = async (label: string, fn: () => Promise<Result>) => {
    setBusy(label);
    setError(null);
    try {
      apply(await fn());
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(null);
    }
  };

  const dirtyReason = dirty ? "Save or discard your edits first" : undefined;

  return (
    <section aria-label={`${result.label} draft`} className="card p-5" data-guide="result-card">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-lg font-semibold">{result.label}</h3>
          <p className="text-xs text-slate-400">
            Version {result.version} · {result.is_edited ? "edited by you" : `generated (${result.provider})`}
          </p>
        </div>
        <div className="flex flex-wrap gap-2" data-guide="result-actions">
          <CopyButton
            text={contentToText(result.label, draft, spec.fields)}
            label="Copy all"
            className="btn-secondary"
            ariaLabel={`Copy all ${result.label} fields`}
          />
          <button
            className="btn-secondary"
            disabled={!!busy || dirty}
            title={dirtyReason ?? "Write a fresh draft for this platform (replaces edits)"}
            onClick={() => {
              if (result.is_edited && !window.confirm("Regenerating replaces your saved edits for this platform. Continue?"))
                return;
              run("all", () => api.regenerate(result.id, undefined, instructions));
            }}
          >
            {busy === "all" ? "Regenerating…" : "↻ Regenerate platform"}
          </button>
        </div>
      </div>

      {notes.length > 0 && (
        <ul className="mb-4 space-y-1 rounded-lg bg-amber-500/10 p-3 text-xs text-amber-200" aria-label="Generator notes">
          {notes.map((n) => (
            <li key={n}>ⓘ {n}</li>
          ))}
        </ul>
      )}

      <div className="space-y-4" key={editorKey}>
        {editable.map((f) => (
          <FieldEditor
            key={f.name}
            spec={f}
            value={draft[f.name] ?? null}
            onChange={(v) => setDraft((d) => ({ ...d, [f.name]: v }))}
            onRegenerate={() => run(f.name, () => api.regenerate(result.id, f.name, instructions))}
            regenerating={busy === f.name}
            regenerateDisabledReason={busy ? "Busy" : dirtyReason}
          />
        ))}
      </div>

      <details className="mt-4 text-sm">
        <summary className="cursor-pointer text-slate-300">Optional instructions for regeneration</summary>
        <textarea
          className="input mt-2"
          rows={2}
          maxLength={500}
          placeholder='e.g. "Make it shorter and more playful" or "Mention the free download"'
          value={instructions}
          onChange={(e) => setInstructions(e.target.value)}
        />
      </details>

      {error && (
        <p role="alert" className="mt-3 rounded-lg bg-red-500/10 p-2 text-sm text-red-300">
          {error}
        </p>
      )}

      <div
        className="sticky bottom-0 mt-4 flex flex-wrap items-center justify-end gap-2 border-t border-white/5 bg-ink-900 pt-3"
        data-guide="save-bar"
      >
        {dirty && <span className="mr-auto text-xs text-amber-300">Unsaved changes</span>}
        {result.is_edited && !dirty && (
          <button
            className="btn-ghost text-sm"
            disabled={!!busy}
            onClick={() => run("revert", () => api.revertResult(result.id))}
          >
            Revert to generated
          </button>
        )}
        <button
          className="btn-secondary"
          disabled={!dirty || !!busy}
          onClick={() => {
            setDraft(result.content);
            setEditorKey((k) => k + 1);
          }}
        >
          Discard
        </button>
        <button
          className="btn-primary"
          disabled={!dirty || !!busy}
          onClick={() => run("save", () => api.editResult(result.id, changed))}
        >
          {busy === "save" ? "Saving…" : "Save changes"}
        </button>
      </div>
    </section>
  );
}
