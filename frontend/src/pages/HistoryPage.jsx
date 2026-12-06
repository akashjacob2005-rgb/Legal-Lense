import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FileText, Loader2, Trash2 } from "lucide-react";
import { deleteDocument, listDocuments } from "../lib/api";

const BAND = { Low: "bg-emerald-100 text-emerald-800", Caution: "bg-amber-100 text-amber-800", High: "bg-red-100 text-red-800" };

export default function HistoryPage() {
  const [docs, setDocs] = useState(null);
  const [error, setError] = useState("");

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

  return (
    <div className="mx-auto max-w-4xl px-5 py-12">
      <h1 className="font-serif text-3xl font-bold text-navy">Your reports</h1>
      {error && <p className="mt-4 text-red-700" role="alert">{error}</p>}
      {docs === null && !error && <Loader2 className="mx-auto mt-12 h-8 w-8 animate-spin text-navy" aria-label="Loading" />}
      {docs?.length === 0 && (
        <p className="mt-8 text-ink/70">
          No reports yet. <Link to="/analyze" className="font-semibold text-navy underline">Analyse your first document</Link>.
        </p>
      )}
      <ul className="mt-8 divide-y divide-sand rounded-2xl border border-sand bg-white">
        {docs?.map((d) => (
          <li key={d.id} className="flex items-center gap-4 p-4">
            <FileText className="h-5 w-5 shrink-0 text-navy" aria-hidden />
            <Link to={`/report/${d.id}`} className="min-w-0 flex-1 hover:underline">
              <p className="truncate font-semibold">{d.title}</p>
              <p className="truncate text-sm text-ink/60">
                {d.filename} · {new Date(d.created_at).toLocaleDateString()}
              </p>
            </Link>
            <span className={`rounded-full px-3 py-1 text-sm font-semibold ${BAND[d.risk_band] ?? ""}`}>
              {d.risk_score} · {d.risk_band}
            </span>
            <button onClick={() => remove(d.id)} aria-label={`Delete ${d.title}`} className="rounded p-2 text-ink/50 hover:bg-sand hover:text-red-700">
              <Trash2 className="h-4 w-4" />
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
