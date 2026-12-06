// "How this report was made": shows OCR, tagging and timing details so a user (or
// an interviewer) can see exactly what the pipeline did.
const sec = (ms) => (ms == null ? "–" : `${(ms / 1000).toFixed(1)} s`);

export default function Diagnostics({ d }) {
  const engines = [...new Set(d.pages.filter((p) => p.engine).map((p) => p.engine))];
  const categories = d.clause_tags.reduce((acc, t) => ({ ...acc, [t.category]: (acc[t.category] ?? 0) + 1 }), {});
  const rows = [
    ["Pages", `${d.pages.length} (${d.ocr_pages} read with OCR${engines.length ? `: ${engines.join(", ")}` : ""})`],
    ["Clauses found", `${d.clause_count}, tagged with ${d.tagger === "legalbert" ? "LegalBERT + keywords" : "keyword rules"}`],
    ["Model", d.model],
    ["Unverified quotes removed", d.unverified_quotes_removed],
    ["Document shortened for the agents", d.context_truncated ? "Yes (highest-risk clauses kept)" : "No"],
    ["Time", `extract ${sec(d.timings_ms.extract)} · agents ${sec(d.timings_ms.agents)} · total ${sec(d.timings_ms.total)}`],
  ];
  if (d.usage?.total_tokens) rows.push(["Tokens", d.usage.total_tokens.toLocaleString()]);

  return (
    <div className="space-y-4 text-sm">
      <dl className="grid grid-cols-1 gap-x-6 gap-y-2 sm:grid-cols-[auto_1fr]">
        {rows.map(([k, v]) => (
          <div key={k} className="contents">
            <dt className="font-semibold text-ink/70">{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
      <div>
        <p className="mb-2 font-semibold text-ink/70">Clause categories</p>
        <div className="flex flex-wrap gap-2">
          {Object.entries(categories)
            .sort((a, b) => b[1] - a[1])
            .map(([name, n]) => (
              <span key={name} className="rounded-full bg-sand/70 px-3 py-1">
                {name.replaceAll("_", " ")} · {n}
              </span>
            ))}
        </div>
      </div>
    </div>
  );
}
