import { Monitor, Moon, Sun } from "lucide-react";
import { useTheme } from "../lib/contexts";

const OPTIONS = [
  { value: "light", label: "Light", icon: Sun },
  { value: "system", label: "System", icon: Monitor },
  { value: "dark", label: "Dark", icon: Moon },
];

/** Compact three-way switch: light / follow the system / dark. */
export default function ThemeToggle({ className = "" }) {
  const { theme, setTheme } = useTheme();
  return (
    <div role="radiogroup" aria-label="Colour theme"
         className={`relative flex items-center rounded-full border border-sand bg-surface/70 p-1 backdrop-blur ${className}`}>
      <span aria-hidden
            className="absolute top-1 bottom-1 w-8 rounded-full bg-navy shadow-md shadow-navy/30 transition-transform duration-300 ease-out"
            style={{ transform: `translateX(${OPTIONS.findIndex((o) => o.value === theme) * 2}rem)` }} />
      {OPTIONS.map(({ value, label, icon: Icon }) => (
        <button key={value} type="button" role="radio" aria-checked={theme === value} title={`${label} theme`}
                onClick={() => setTheme(value)}
                className={`relative z-10 grid h-8 w-8 place-items-center rounded-full transition-colors ${
                  theme === value ? "text-on-navy" : "text-ink/55 hover:text-ink"
                }`}>
          <Icon className="h-4 w-4" aria-hidden />
          <span className="sr-only">{label}</span>
        </button>
      ))}
    </div>
  );
}

/** Larger picker for the account page. */
export function ThemeCards() {
  const { theme, setTheme } = useTheme();
  return (
    <div role="radiogroup" aria-label="Colour theme" className="grid grid-cols-3 gap-3">
      {OPTIONS.map(({ value, label, icon: Icon }) => {
        const active = theme === value;
        return (
          <button key={value} type="button" role="radio" aria-checked={active} onClick={() => setTheme(value)}
                  className={`group rounded-xl border p-3 text-left transition ${
                    active ? "border-navy ring-4 ring-navy/15" : "border-sand hover:border-ink/25"
                  }`}>
            <Preview kind={value} />
            <span className="mt-3 flex items-center gap-2 text-sm font-semibold">
              <Icon className={`h-4 w-4 ${active ? "text-navy" : "text-ink/50"}`} aria-hidden /> {label}
            </span>
          </button>
        );
      })}
    </div>
  );
}

function Preview({ kind }) {
  const light = <MiniPage bg="#f7f5f0" card="#ffffff" line="#d8d2c5" accent="#1d2d5f" />;
  const dark = <MiniPage bg="#0a0e1a" card="#111729" line="#2a3452" accent="#a9bcff" />;
  if (kind === "light") return light;
  if (kind === "dark") return dark;
  return (
    <div className="relative">
      {light}
      <div className="absolute inset-0 [clip-path:polygon(100%_0,100%_100%,0_100%)]">{dark}</div>
    </div>
  );
}

function MiniPage({ bg, card, line, accent }) {
  return (
    <div className="h-16 overflow-hidden rounded-lg border border-black/5 p-2" style={{ background: bg }}>
      <div className="h-full rounded-md p-1.5" style={{ background: card }}>
        <div className="h-1.5 w-8 rounded-full" style={{ background: accent }} />
        <div className="mt-1.5 h-1 w-14 rounded-full" style={{ background: line }} />
        <div className="mt-1 h-1 w-10 rounded-full" style={{ background: line }} />
      </div>
    </div>
  );
}
