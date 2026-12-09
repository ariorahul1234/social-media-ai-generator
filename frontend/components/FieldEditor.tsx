"use client";

import { useId, useState } from "react";
import CopyButton from "./CopyButton";
import { fieldToText, textToField } from "@/lib/format";
import type { ContentValue, FieldSpec } from "@/lib/types";

interface Props {
  spec: FieldSpec;
  value: ContentValue;
  onChange: (value: ContentValue) => void;
  onRegenerate?: () => void;
  regenerating?: boolean;
  regenerateDisabledReason?: string;
}

/** One editable field with a counter, a copy button and a per-field regenerate button. */
export default function FieldEditor({
  spec,
  value,
  onChange,
  onRegenerate,
  regenerating,
  regenerateDisabledReason,
}: Props) {
  const id = useId();
  const isList = spec.kind === "list" || spec.kind === "hashtags";
  const [text, setText] = useState(() =>
    isList && Array.isArray(value) ? value.join(spec.kind === "hashtags" ? " " : "\n") : fieldToText(value, spec.kind),
  );
  const parsed = textToField(text, spec.kind);
  const count = isList ? (parsed as string[]).length : text.length;
  const limit = isList ? spec.max_items : spec.max_length;
  const over = limit != null && count > limit;
  const multiline = spec.kind === "textarea" || isList;
  const rows = spec.kind === "textarea" ? 6 : 3;

  const update = (t: string) => {
    setText(t);
    onChange(textToField(t, spec.kind));
  };

  return (
    <div className="group" data-field={spec.name}>
      <div className="mb-1 flex items-end justify-between gap-2">
        <label htmlFor={id} className="text-sm font-medium text-slate-200">
          {spec.label}
          {!spec.required && <span className="ml-1 text-xs font-normal text-slate-400">(optional)</span>}
        </label>
        <div className="flex items-center gap-1" data-guide={`field-actions-${spec.name}`}>
          <span className={`text-xs tabular-nums ${over ? "font-semibold text-red-400" : "text-slate-400"}`}>
            {count}
            {limit != null && `/${limit}`}
            {isList && " items"}
          </span>
          {onRegenerate && (
            <button
              type="button"
              className="btn-ghost text-xs"
              onClick={onRegenerate}
              disabled={regenerating || !!regenerateDisabledReason}
              title={regenerateDisabledReason ?? `Write a new ${spec.label.toLowerCase()}`}
              aria-label={`Regenerate ${spec.label}`}
            >
              {regenerating ? "Regenerating…" : "↻ Regenerate"}
            </button>
          )}
          <CopyButton
            text={fieldToText(parsed, spec.kind)}
            ariaLabel={`Copy ${spec.label}`}
            className="btn-ghost text-xs"
          />
        </div>
      </div>
      {multiline ? (
        <textarea
          id={id}
          className={`input font-normal ${over ? "border-red-500" : ""}`}
          rows={rows}
          value={text}
          onChange={(e) => update(e.target.value)}
          aria-invalid={over}
          aria-describedby={`${id}-hint`}
        />
      ) : (
        <input
          id={id}
          className={`input ${over ? "border-red-500" : ""}`}
          value={text}
          onChange={(e) => update(e.target.value)}
          aria-invalid={over}
          aria-describedby={`${id}-hint`}
        />
      )}
      <p id={`${id}-hint`} className="hint">
        {spec.help}
        {spec.kind === "list" && " One per line or comma-separated."}
        {spec.kind === "hashtags" && " Separate with spaces or commas; # is added automatically."}
      </p>
    </div>
  );
}
