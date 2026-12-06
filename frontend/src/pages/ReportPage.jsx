import { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { AlertTriangle, ArrowLeft, Info, Printer } from "lucide-react";
import { PageLoader } from "../components/ui";
import { getDocument } from "../lib/api";
import RiskGauge from "../components/RiskGauge";
import RiskList from "../components/RiskList";
import Diagnostics from "../components/Diagnostics";

function Card({ title, children, className = "" }) {
  return (
    <section className={`card p-6 ${className}`}>
      {title && <h2 className="mb-4 font-serif text-xl font-bold">{title}</h2>}
      {children}
    </section>
  );
}

export default function ReportPage() {
  const { id } = useParams();
  const { state } = useLocation();
  const initial = state?.result?.id === id ? state.result : null;
  const [result, setResult] = useState(initial);
  const [error, setError] = useState("");

  useEffect(() => {
    if (result?.id === id) return;
    getDocument(id).then(setResult).catch((e) => setError(e.message));
  }, [id, result]);

  if (error) {
    return (
      <div className="mx-auto max-w-2xl px-5 py-16 text-center">
        <p className="text-red-600 dark:text-red-300">{error}</p>
        <Link to="/history" className="btn-ghost mt-6">Back to your reports</Link>
      </div>
    );
  }
  if (!result) {
    return <PageLoader label="Loading report" />;
  }

  const r = result.report;
  return (
    <div className="mx-auto max-w-6xl animate-fade-up px-5 py-10">
      <div className="no-print mb-6 flex items-center justify-between">
        <Link to="/history" className="flex items-center gap-1 text-sm font-semibold text-navy hover:underline">
          <ArrowLeft className="h-4 w-4" aria-hidden /> All reports
        </Link>
        <button onClick={() => window.print()} className="btn-ghost px-4 py-2 text-sm">
          <Printer className="h-4 w-4" aria-hidden /> Print or save as PDF
        </button>
      </div>

      <header className="mb-8">
        <p className="text-sm text-ink/55">
          {result.filename} · {new Date(result.created_at).toLocaleString()}
          {result.cached && " · loaded from history"}
        </p>
        <h1 className="mt-1 font-serif text-3xl font-bold tracking-tight md:text-4xl">{r.title}</h1>
      </header>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <div className="flex items-start gap-3 rounded-xl bg-linear-to-br from-navy to-navy-dark p-5 text-on-navy shadow-lg shadow-navy/20 dark:border dark:border-navy/30 dark:from-navy/20 dark:to-navy/5 dark:text-ink dark:shadow-none">
            <AlertTriangle className="mt-1 h-5 w-5 shrink-0" aria-hidden />
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider opacity-70">Bottom line</p>
              <p className="mt-1 text-lg">{r.bottom_line}</p>
            </div>
          </div>
          <div className="mt-6 grid gap-6 md:grid-cols-2">
            <div>
              <h3 className="mb-2 font-semibold text-navy">{r.summary.document_type}</h3>
              <ul className="space-y-1 text-sm">
                {r.summary.parties.map((p) => <li key={p}>• {p}</li>)}
              </ul>
            </div>
            <div>
              <h3 className="mb-2 font-semibold text-navy">Key points</h3>
              <ul className="list-disc space-y-1 pl-5 text-sm">
                {r.summary.key_points.map((k) => <li key={k}>{k}</li>)}
              </ul>
            </div>
          </div>
        </Card>

        <Card title="Risk score">
          <RiskGauge score={result.risk_score} band={result.risk_band} />
          <p className="mt-4 text-xs text-ink/60">
            Calculated from the verified risky clauses below (High, Medium, Low), not guessed by the AI, so the same
            document always gets the same score.
          </p>
        </Card>

        <Card title={`Clauses to watch (${r.risks.length})`} className="lg:col-span-2">
          <RiskList risks={r.risks} />
        </Card>

        <Card title="Questions to ask before signing">
          {r.questions_to_ask.length ? (
            <ol className="list-decimal space-y-2 pl-5 text-sm">
              {r.questions_to_ask.map((q) => <li key={q}>{q}</li>)}
            </ol>
          ) : (
            <p className="text-sm text-ink/55">None suggested.</p>
          )}
        </Card>

        <Card title="In plain English" className="lg:col-span-2">
          <div className="space-y-3 leading-relaxed">
            {r.plain_english.split(/\n\s*\n/).map((p) => <p key={p.slice(0, 30)}>{p}</p>)}
          </div>
        </Card>

        <Card title="Legal terms explained">
          <dl className="space-y-4 text-sm">
            {r.terms.map((t) => (
              <div key={t.term}>
                <dt className="font-semibold text-navy">{t.term}</dt>
                <dd className="mt-1">{t.meaning}</dd>
                <dd className="mt-1 text-ink/60">{t.why_it_matters}</dd>
              </div>
            ))}
          </dl>
        </Card>

        <Card className="lg:col-span-3">
          <details>
            <summary className="cursor-pointer font-serif text-xl font-bold">How this report was made</summary>
            <div className="mt-4">
              <Diagnostics d={result.diagnostics} />
            </div>
          </details>
        </Card>
      </div>

      <p className="mt-8 flex items-start gap-2 rounded-xl border border-sand bg-sand/40 p-4 text-sm text-ink/75">
        <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden /> {result.disclaimer}
      </p>
    </div>
  );
}
