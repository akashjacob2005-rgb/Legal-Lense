import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronRight, FileText, Plus, Search, Trash2 } from "lucide-react";
import { PageLoader } from "../components/ui";
import { deleteDocument, listDocuments } from "../lib/api";

const BAND = {
  Low: "bg-emerald-500/10 text-emerald-700 ring-emerald-500/25 dark:text-emerald-300",
  Caution: "bg-amber-500/10 text-amber-700 ring-amber-500/25 dark:text-amber-300",
  High: "bg-red-500/10 text-red-700 ring-red-500/25 dark:text-red-300",
};

export default function HistoryPage() {
  const [docs, setDocs] = useState(null);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");

  useEffect(() => {
    listDocuments().then(setDocs).catch((e) => setError(e.message));
  }, []);

  async function remove(id) {
    if (!window.confirm("Delete this report?")) return;
    try {
      await deleteDocument(id);
      setDocs((d) => d.filter((x) => x.id !== id));
    } catch (e) {
      setError(e.message);
    }
  }

  const q = query.trim().toLowerCase();
  const shown = docs?.filter((d) => !q || `${d.title} ${d.filename}`.toLowerCase().includes(q));

  return (
    <div className="mx-auto max-w-4xl animate-fade-up px-5 py-12">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wider text-gold">History</p>
          <h1 className="mt-1 font-serif text-4xl font-bold tracking-tight">Your reports</h1>
        </div>
        <Link to="/analyze" className="btn-primary px-4 py-2.5 text-sm">
          <Plus className="h-4 w-4" aria-hidden /> New analysis
        </Link>
      </div>

      {error && <p className="mt-6 text-red-600 dark:text-red-300" role="alert">{error}</p>}
      {docs === null && !error && <PageLoader label="Loading your reports" />}

      {docs?.length === 0 && (
        <div className="card mt-8 px-6 py-16 text-center">
          <span className="mx-auto grid h-16 w-16 place-items-center rounded-2xl bg-navy/10 text-navy">
            <FileText className="h-7 w-7" aria-hidden />
          </span>
          <h2 className="mt-5 text-xl font-bold">No reports yet</h2>
          <p className="mx-auto mt-2 max-w-sm text-ink/60">Upload a contract and your first plain-language, risk-checked report will appear here.</p>
          <Link to="/analyze" className="btn-primary mt-6">Analyse your first document</Link>
        </div>
      )}

      {docs?.length > 0 && (
        <>
          <div className="relative mt-8">
            <Search className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-ink/40" aria-hidden />
            <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search your reports"
                   aria-label="Search your reports"
                   className="w-full rounded-xl border border-sand bg-surface py-3 pl-11 pr-4 shadow-sm outline-none transition placeholder:text-ink/40 focus:border-navy focus:ring-4 focus:ring-navy/15" />
          </div>
          <ul className="card mt-4 divide-y divide-sand overflow-hidden">
            {shown.map((d) => (
              <li key={d.id} className="group flex items-center gap-4 p-4 transition hover:bg-paper/60 sm:px-5">
                <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-navy/10 text-navy">
                  <FileText className="h-5 w-5" aria-hidden />
                </span>
                <Link to={`/report/${d.id}`} className="min-w-0 flex-1">
                  <p className="truncate font-semibold group-hover:text-navy">{d.title}</p>
                  <p className="truncate text-sm text-ink/55">
                    {d.filename} · {new Date(d.created_at).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" })}
                  </p>
                </Link>
                <span className={`hidden rounded-full px-3 py-1 text-sm font-semibold ring-1 sm:inline ${BAND[d.risk_band] ?? ""}`}>
                  {d.risk_score} · {d.risk_band}
                </span>
                <button onClick={() => remove(d.id)} aria-label={`Delete ${d.title}`}
                        className="rounded-lg p-2 text-ink/40 transition hover:bg-red-500/10 hover:text-red-600 dark:hover:text-red-300">
                  <Trash2 className="h-4 w-4" />
                </button>
                <ChevronRight className="hidden h-4 w-4 text-ink/30 transition group-hover:translate-x-0.5 sm:block" aria-hidden />
              </li>
            ))}
            {shown.length === 0 && <li className="p-8 text-center text-ink/55">No reports match “{query}”.</li>}
          </ul>
        </>
      )}
    </div>
  );
}
