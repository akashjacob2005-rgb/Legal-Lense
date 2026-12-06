import { Link } from "react-router-dom";
import {
  ArrowRight, BadgeCheck, BookOpenText, FileScan, Languages, ListChecks, MessageSquareText, ShieldCheck, Sparkles, Tags,
} from "lucide-react";
import { useAuth } from "../lib/contexts";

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

const STATS = [
  ["4", "AI agents per document"],
  ["3", "OCR engines for scans"],
  ["0–100", "explainable risk score"],
];

function CTA({ user, className = "" }) {
  return user ? (
    <div className={`flex flex-wrap gap-3 ${className}`}>
      <Link to="/analyze" className="btn-primary group">
        Analyse a document <ArrowRight className="h-4 w-4 transition group-hover:translate-x-0.5" aria-hidden />
      </Link>
      <Link to="/history" className="btn-ghost">Your reports</Link>
    </div>
  ) : (
    <div className={`flex flex-wrap gap-3 ${className}`}>
      <Link to="/register" className="btn-primary group">
        Get started free <ArrowRight className="h-4 w-4 transition group-hover:translate-x-0.5" aria-hidden />
      </Link>
      <Link to="/login" className="btn-ghost">Sign in</Link>
    </div>
  );
}

export default function HomePage() {
  const { user } = useAuth();
  return (
    <div>
      <section className="mx-auto grid max-w-6xl items-center gap-14 px-5 pb-20 pt-12 md:pt-20 lg:grid-cols-[1.1fr_1fr]">
        <div className="animate-fade-up">
          <span className="inline-flex items-center gap-2 rounded-full border border-sand bg-surface/70 px-3 py-1 text-xs font-semibold text-ink/70 backdrop-blur">
            <Sparkles className="h-3.5 w-3.5 text-gold" aria-hidden /> Agentic AI for legal documents
          </span>
          <h1 className="mt-6 font-serif text-5xl font-bold leading-[1.05] tracking-tight md:text-6xl">
            Understand a contract <span className="text-gradient">before you sign it.</span>
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-relaxed text-ink/70">
            Upload a lease, NDA or employment contract. Four AI agents summarise it, explain the jargon, translate it into
            plain English and flag the clauses that put you at risk.
          </p>
          <CTA user={user} className="mt-9" />
          <dl className="mt-12 grid max-w-lg grid-cols-3 gap-6 border-t border-sand pt-6">
            {STATS.map(([n, label]) => (
              <div key={label}>
                <dt className="sr-only">{label}</dt>
                <dd className="font-serif text-3xl font-bold text-navy">{n}</dd>
                <dd className="mt-1 text-xs leading-snug text-ink/55">{label}</dd>
              </div>
            ))}
          </dl>
        </div>

        <figure aria-label="Agent workflow" className="relative animate-fade-up [animation-delay:120ms]">
          <div aria-hidden className="absolute -inset-6 -z-10 rounded-[2rem] bg-linear-to-br from-navy/20 via-transparent to-gold/20 blur-2xl" />
          <div className="card p-6">
            <figcaption className="mb-4 flex items-center justify-between text-sm font-semibold text-ink/60">
              The four-agent workflow
              <span className="flex items-center gap-1.5 text-xs text-emerald-600 dark:text-emerald-300">
                <span className="relative flex h-2 w-2">
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
                  <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-500" />
                </span>
                running in parallel
              </span>
            </figcaption>
            <div className="grid gap-3">
              {AGENTS.map(({ icon: Icon, name, text }) => (
                <div key={name} className="flex items-start gap-3 rounded-xl border border-sand/70 bg-paper/60 p-3.5 transition hover:border-navy/25 hover:bg-paper">
                  <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-navy/10 text-navy">
                    <Icon className="h-4.5 w-4.5" aria-hidden />
                  </span>
                  <div>
                    <p className="font-semibold">{name}</p>
                    <p className="text-sm text-ink/60">{text}</p>
                  </div>
                </div>
              ))}
            </div>
            <div aria-hidden className="mx-auto my-2 h-6 w-px bg-linear-to-b from-sand to-navy/50" />
            <div className="flex items-start gap-3 rounded-xl bg-navy p-4 text-on-navy shadow-lg shadow-navy/25">
              <MessageSquareText className="mt-0.5 h-5 w-5 shrink-0" aria-hidden />
              <div>
                <p className="font-semibold">Response composer</p>
                <p className="text-sm opacity-80">Merges everything into one clear, risk-scored report.</p>
              </div>
            </div>
          </div>
        </figure>
      </section>

      <section id="how" className="border-y border-sand/80 bg-surface/50 backdrop-blur-sm">
        <div className="mx-auto max-w-6xl px-5 py-20">
          <p className="text-sm font-semibold uppercase tracking-wider text-gold">How it works</p>
          <h2 className="mt-2 max-w-2xl font-serif text-4xl font-bold tracking-tight">From fine print to a clear answer in under a minute.</h2>
          <div className="mt-12 grid gap-6 md:grid-cols-3">
            {STEPS.map(({ icon: Icon, title, text }, i) => (
              <div key={title} className="card group p-7 transition hover:-translate-y-1">
                <div className="flex items-center justify-between">
                  <span className="grid h-12 w-12 place-items-center rounded-2xl bg-navy text-on-navy shadow-lg shadow-navy/25 transition group-hover:scale-105">
                    <Icon className="h-6 w-6" aria-hidden />
                  </span>
                  <span className="font-serif text-4xl font-bold text-sand">0{i + 1}</span>
                </div>
                <h3 className="mt-6 text-lg font-bold">{title}</h3>
                <p className="mt-2 leading-relaxed text-ink/65">{text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-5 py-20">
        <div className="relative overflow-hidden rounded-3xl bg-[#0d1430] px-8 py-14 text-center text-[#eef1fa] shadow-2xl sm:px-16">
          <div aria-hidden className="absolute inset-0"
               style={{ background: "radial-gradient(30rem 20rem at 15% 0%, rgba(120,146,255,.35), transparent 60%), radial-gradient(28rem 20rem at 85% 100%, rgba(229,192,123,.28), transparent 60%)" }} />
          <div className="relative">
            <BadgeCheck className="mx-auto h-10 w-10 text-[#e5c07b]" aria-hidden />
            <h2 className="mt-4 font-serif text-3xl font-bold sm:text-4xl">Every quote checked. Nothing invented.</h2>
            <p className="mx-auto mt-3 max-w-xl text-[#eef1fa]/75">
              If the AI quotes a clause that isn’t really in your document, Legal Lense removes it before you ever see it.
            </p>
            <Link to={user ? "/analyze" : "/register"}
                  className="mt-8 inline-flex items-center gap-2 rounded-xl bg-[#eef1fa] px-6 py-3 font-semibold text-[#0d1430] transition hover:-translate-y-px hover:bg-white">
              {user ? "Analyse a document" : "Create your free account"} <ArrowRight className="h-4 w-4" aria-hidden />
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
