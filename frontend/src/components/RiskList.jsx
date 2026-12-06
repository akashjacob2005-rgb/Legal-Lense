import { BadgeCheck, Lightbulb } from "lucide-react";

const SEVERITY = {
  High: "border-red-500 bg-red-50 text-red-800 dark:bg-red-500/10 dark:text-red-200",
  Medium: "border-amber-500 bg-amber-50 text-amber-800 dark:bg-amber-500/10 dark:text-amber-200",
  Low: "border-emerald-500 bg-emerald-50 text-emerald-800 dark:bg-emerald-500/10 dark:text-emerald-200",
};
const ORDER = { High: 0, Medium: 1, Low: 2 };

const pretty = (s) => (s ? s.replaceAll("_", " ") : "");

export default function RiskList({ risks }) {
  if (!risks?.length) {
    return <p className="text-ink/70">No clearly unfavourable clauses were found. Still read the key points before signing.</p>;
  }
  const sorted = [...risks].sort((a, b) => ORDER[a.severity] - ORDER[b.severity]);

  return (
    <ol className="space-y-4">
      {sorted.map((r) => (
        <li key={`${r.clause_index}-${r.quote.slice(0, 40)}`} className={`rounded-xl border-l-4 p-4 transition hover:shadow-md ${SEVERITY[r.severity]}`}>
          <div className="flex flex-wrap items-center gap-2 text-xs font-semibold uppercase tracking-wide">
            <span>{r.severity}</span>
            <span className="opacity-50">·</span>
            <span>{r.risk_type}</span>
            {r.category && <span className="rounded bg-surface/70 px-2 py-0.5 normal-case">{pretty(r.category)}</span>}
            {r.verified && (
              <span className="ml-auto flex items-center gap-1 normal-case text-emerald-700 dark:text-emerald-300" title="This exact text was found in your document">
                <BadgeCheck className="h-4 w-4" aria-hidden /> Found in document{r.clause_index != null && `, clause ${r.clause_index}`}
              </span>
            )}
          </div>
          <blockquote className="mt-3 border-l-2 border-current/30 pl-3 font-serif text-ink">“{r.quote}”</blockquote>
          <p className="mt-3 text-sm text-ink/80">{r.explanation}</p>
          <p className="mt-2 flex items-start gap-2 text-sm text-ink">
            <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-navy" aria-hidden />
            <span><strong>Before signing:</strong> {r.suggestion}</span>
          </p>
        </li>
      ))}
    </ol>
  );
}
