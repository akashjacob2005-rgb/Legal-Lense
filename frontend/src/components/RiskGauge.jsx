// Semicircle gauge drawn in SVG: green below 40, amber 40-60, red above 60,
// matching the backend's risk bands.
const BANDS = [
  { from: 0, to: 40, color: "#2f9e62" },
  { from: 40, to: 60, color: "#e0a526" },
  { from: 60, to: 100, color: "#d1433f" },
];

function polar(cx, cy, r, value) {
  const angle = Math.PI * (1 - value / 100);
  return [cx + r * Math.cos(angle), cy - r * Math.sin(angle)];
}

function arc(cx, cy, r, from, to) {
  const [x1, y1] = polar(cx, cy, r, from);
  const [x2, y2] = polar(cx, cy, r, to);
  return `M ${x1} ${y1} A ${r} ${r} 0 0 1 ${x2} ${y2}`;
}

export default function RiskGauge({ score, band }) {
  const value = Math.max(0, Math.min(100, Number(score) || 0));
  const [nx, ny] = polar(100, 100, 62, value);
  const color = BANDS.find((b) => value < b.to || b.to === 100).color;

  return (
    <figure className="text-center">
      <svg viewBox="0 0 200 118" className="mx-auto w-full max-w-[240px] text-ink" role="img"
           aria-label={`Risk score ${value} out of 100, ${band}`}>
        {BANDS.map((b) => (
          <path key={b.from} d={arc(100, 100, 80, b.from, b.to)} stroke={b.color} strokeWidth="18" fill="none" opacity="0.9" />
        ))}
        <line x1="100" y1="100" x2={nx} y2={ny} stroke="currentColor" strokeWidth="4" strokeLinecap="round" />
        <circle cx="100" cy="100" r="7" fill="currentColor" />
      </svg>
      <figcaption>
        <span className="text-4xl font-bold" style={{ color }}>{value}</span>
        <span className="text-ink/50"> / 100</span>
        <p className="mt-1 text-sm font-semibold uppercase tracking-wide" style={{ color }}>{band} risk</p>
      </figcaption>
    </figure>
  );
}
