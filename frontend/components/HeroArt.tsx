/** Decorative hero illustration: play tile, clapperboard and a rising chart (no third-party logos). */
export default function HeroArt({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 420 200" className={className} aria-hidden>
      <defs>
        <linearGradient id="hp" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#a78bfa" />
          <stop offset="1" stopColor="#6d28d9" />
        </linearGradient>
        <linearGradient id="hb" x1="0" y1="1" x2="0" y2="0">
          <stop offset="0" stopColor="#6d28d9" stopOpacity="0.3" />
          <stop offset="1" stopColor="#c084fc" />
        </linearGradient>
        <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="14" />
        </filter>
      </defs>
      <ellipse cx="220" cy="120" rx="170" ry="60" fill="#7c3aed" opacity="0.35" filter="url(#glow)" />
      {/* chart bars */}
      <rect x="318" y="120" width="20" height="50" rx="4" fill="url(#hb)" />
      <rect x="346" y="96" width="20" height="74" rx="4" fill="url(#hb)" />
      <rect x="374" y="64" width="20" height="106" rx="4" fill="url(#hb)" />
      <path d="M300 128 L340 98 L362 110 L404 40" stroke="#c084fc" strokeWidth="7" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M390 36 L410 32 L406 52 Z" fill="#c084fc" />
      {/* clapperboard */}
      <g transform="translate(200 70) rotate(-8)">
        <rect x="0" y="34" width="110" height="78" rx="8" fill="#1d1a32" stroke="#3a3559" strokeWidth="2" />
        <g transform="rotate(-16 0 34)">
          <rect x="0" y="12" width="110" height="22" rx="4" fill="#e2e8f0" />
          {[0, 1, 2, 3, 4].map((i) => (
            <path key={i} d={`M${8 + i * 22} 12 L${20 + i * 22} 34 L${30 + i * 22} 34 L${18 + i * 22} 12 Z`} fill="#12101f" />
          ))}
        </g>
        <rect x="14" y="52" width="82" height="6" rx="3" fill="#3a3559" />
        <rect x="14" y="66" width="60" height="6" rx="3" fill="#3a3559" />
      </g>
      {/* play tile */}
      <g transform="translate(110 40) rotate(-10)">
        <rect x="0" y="0" width="120" height="88" rx="22" fill="url(#hp)" />
        <rect x="0" y="0" width="120" height="88" rx="22" fill="none" stroke="#ddd6fe" strokeOpacity="0.4" strokeWidth="2" />
        <path d="M48 26 L48 62 L80 44 Z" fill="#fff" />
      </g>
      {/* sparkles */}
      <path d="M72 46 l4 10 10 4 -10 4 -4 10 -4 -10 -10 -4 10 -4z" fill="#ddd6fe" />
      <path d="M300 22 l2.5 6 6 2.5 -6 2.5 -2.5 6 -2.5 -6 -6 -2.5 6 -2.5z" fill="#ddd6fe" opacity="0.8" />
    </svg>
  );
}
