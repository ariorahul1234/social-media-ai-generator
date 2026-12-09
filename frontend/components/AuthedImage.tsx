"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

/** <img> for private media: fetched with the auth header and shown via an object URL. */
export default function AuthedImage({ path, alt, className }: { path: string; alt: string; className?: string }) {
  const [src, setSrc] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let url: string | null = null;
    let cancelled = false;
    api
      .blob(path)
      .then((b) => {
        if (cancelled) return;
        url = URL.createObjectURL(b);
        setSrc(url);
      })
      .catch(() => !cancelled && setFailed(true));
    return () => {
      cancelled = true;
      if (url) URL.revokeObjectURL(url);
    };
  }, [path]);

  if (failed) return <div className={`grid place-items-center bg-white/5 text-xs text-slate-400 ${className}`}>No image</div>;
  if (!src) return <div className={`animate-pulse bg-white/5 ${className}`} aria-label="Loading image" />;
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={src} alt={alt} className={className} />;
}
