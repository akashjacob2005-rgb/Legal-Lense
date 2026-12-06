import { Link } from "react-router-dom";
import { BookOpenText, FileScan, Languages, ListChecks, MessageSquareText, ShieldCheck, Tags } from "lucide-react";

const AGENTS = [
  { icon: ListChecks, name: "Summarizer", text: "Who is bound, for how long, and what each side must do." },
  { icon: BookOpenText, name: "Terminology explainer", text: "Jargon like indemnity or force majeure, in everyday words." },
  { icon: Languages, name: "Plain-language interpreter", text: "What the document means for you, and which clauses could hurt you." },
];

const STEPS = [
  { icon: FileScan, title: "Reads any document", text: "PDF, Word, text or a photo. Scanned pages go through Tesseract, DocTR and PaddleOCR, and the most confident reading wins." },
  { icon: Tags, title: "Understands the structure", text: "The contract is split into clauses and LegalBERT tags each one: liability, termination, payment, renewal and more." },
  { icon: ShieldCheck, title: "Checks its own work", text: "Every risky clause the AI quotes is matched against your document. Quotes that are not really there are thrown away." },
];

export default function HomePage() {
  return (
    <div>
      <section className="mx-auto grid max-w-6xl gap-10 px-5 py-16 md:grid-cols-2 md:py-24">
        <div>
          <p className="mb-3 text-sm font-semibold uppercase tracking-wider text-navy/70">Agentic AI for legal documents</p>
          <h1 className="font-serif text-4xl font-bold leading-tight text-navy md:text-5xl">
            Understand a contract before you sign it.
          </h1>
          <p className="mt-5 text-lg text-ink/80">
            Upload a lease, NDA or employment contract. Four AI agents summarise it, explain the jargon, translate it into
            plain English and flag the clauses that put you at risk.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link to="/analyze" className="rounded-lg bg-navy px-6 py-3 font-semibold text-paper shadow hover:bg-navy-dark">
              Analyse a document
            </Link>
            <a href="#how" className="rounded-lg border border-navy/30 px-6 py-3 font-semibold text-navy hover:bg-sand">
              How it works
            </a>
          </div>
        </div>

        <figure aria-label="Agent workflow" className="rounded-2xl border border-sand bg-white p-6 shadow-sm">
          <figcaption className="mb-4 text-sm font-semibold text-ink/60">The four-agent workflow</figcaption>
          <div className="grid gap-3">
            {AGENTS.map(({ icon: Icon, name, text }) => (
              <div key={name} className="flex items-start gap-3 rounded-lg bg-paper p-3">
                <Icon className="mt-0.5 h-5 w-5 shrink-0 text-navy" aria-hidden />
                <div>
                  <p className="font-semibold text-navy">{name}</p>
                  <p className="text-sm text-ink/70">{text}</p>
                </div>
              </div>
            ))}
          </div>
          <p className="my-2 text-center text-xs font-semibold uppercase tracking-wider text-ink/50">run in parallel, then</p>
          <div className="flex items-start gap-3 rounded-lg bg-navy p-3 text-paper">
            <MessageSquareText className="mt-0.5 h-5 w-5 shrink-0" aria-hidden />
            <div>
              <p className="font-semibold">Response composer</p>
              <p className="text-sm text-paper/80">Merges everything into one clear, risk-scored report.</p>
            </div>
          </div>
        </figure>
      </section>

      <section id="how" className="border-t border-sand bg-white">
        <div className="mx-auto max-w-6xl px-5 py-16">
          <h2 className="font-serif text-3xl font-bold text-navy">How it works</h2>
          <div className="mt-8 grid gap-6 md:grid-cols-3">
            {STEPS.map(({ icon: Icon, title, text }) => (
              <div key={title} className="rounded-xl border border-sand p-6">
                <Icon className="h-8 w-8 text-navy" aria-hidden />
                <h3 className="mt-4 text-lg font-semibold">{title}</h3>
                <p className="mt-2 text-ink/70">{text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
