import { useId } from "react";

/** Tiny trend line for stat cards. Draws a flat baseline when there is no data. */
export default function Sparkline({ data, color, className = "h-12 w-28" }: { data: number[]; color: string; className?: string }) {
  const id = useId().replace(/:/g, "");
  const w = 112;
  const h = 48;
  const pad = 4;
  const max = Math.max(1, ...data);
  const n = Math.max(2, data.length);
  const pts = (data.length ? data : [0, 0]).map((v, i) => {
    const x = pad + (i * (w - pad * 2)) / (n - 1);
    const y = h - pad - (v / max) * (h - pad * 2);
    return [x, y] as const;
  });
  const line = pts.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  const area = `${line} L${pts[pts.length - 1][0].toFixed(1)},${h} L${pts[0][0].toFixed(1)},${h} Z`;
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className={className} aria-hidden preserveAspectRatio="none">
      <defs>
        <linearGradient id={`f${id}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={color} stopOpacity="0.35" />
          <stop offset="1" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={area} fill={`url(#f${id})`} />
      <path d={line} fill="none" stroke={color} strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
