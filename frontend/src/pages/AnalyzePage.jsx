import { useEffect, useRef, useState } from "react";
import { useDropzone } from "react-dropzone";
import { useNavigate } from "react-router-dom";
import { AlertCircle, CheckCircle2, FileText, Lock, Upload, X } from "lucide-react";
import { Spinner } from "../components/ui";
import { analyzeDocument } from "../lib/api";

const MAX_MB = 20;
const STAGES = [
  "Reading the document (OCR for scanned pages)…",
  "Splitting it into clauses and tagging them…",
  "Four agents are reviewing it in parallel…",
  "Checking every quoted clause against your document…",
];

export default function AnalyzePage() {
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [stage, setStage] = useState(0);
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const abortRef = useRef(null);

  // The API answers once at the end, so stages advance on a timer to show what is happening.
  useEffect(() => {
    if (!busy) return undefined;
    const id = setInterval(() => setStage((s) => Math.min(s + 1, STAGES.length - 1)), 6000);
    return () => clearInterval(id);
  }, [busy]);

  useEffect(() => () => abortRef.current?.abort(), []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    multiple: false,
    maxSize: MAX_MB * 1024 * 1024,
    accept: {
      "application/pdf": [".pdf"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
      "text/plain": [".txt"],
      "image/png": [".png"],
      "image/jpeg": [".jpg", ".jpeg"],
    },
    onDrop: (accepted, rejected) => {
      setError(rejected.length ? `That file can't be used: ${rejected[0].errors[0].message}` : "");
      if (accepted.length) setFile(accepted[0]);
    },
  });

  async function start() {
    if (!file) return;
    setBusy(true);
    setStage(0);
    setError("");
    abortRef.current = new AbortController();
    try {
      const result = await analyzeDocument(file, { signal: abortRef.current.signal });
      navigate(`/report/${result.id}`, { state: { result } });
    } catch (err) {
      if (err.name !== "AbortError") setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl animate-fade-up px-5 py-14">
      <p className="text-sm font-semibold uppercase tracking-wider text-gold">New report</p>
      <h1 className="mt-1 font-serif text-4xl font-bold tracking-tight">Analyse a document</h1>
      <p className="mt-2 text-ink/65">PDF, Word, text, or a photo of a printed page. Up to {MAX_MB} MB.</p>

      <div className="card mt-8 p-6 sm:p-8">
        {busy ? (
          <div className="py-8 text-center" role="status" aria-live="polite">
            <div className="relative mx-auto h-20 w-20">
              <span className="absolute inset-0 animate-ping rounded-full bg-navy/15" />
              <span className="relative grid h-20 w-20 place-items-center rounded-full bg-navy/10 text-navy">
                <Spinner className="h-9 w-9" />
              </span>
            </div>
            <p className="mt-6 text-lg font-semibold">{STAGES[stage]}</p>
            <p className="mt-1 text-sm text-ink/55">This usually takes 20–60 seconds.</p>
            <div className="mx-auto mt-6 h-1.5 max-w-sm overflow-hidden rounded-full bg-sand">
              <div className="h-full rounded-full bg-linear-to-r from-navy to-gold transition-all duration-1000"
                   style={{ width: `${((stage + 1) / STAGES.length) * 90}%` }} />
            </div>
            <ol className="mx-auto mt-6 max-w-sm space-y-2.5 text-left text-sm">
              {STAGES.map((s, i) => (
                <li key={s} className={`flex items-center gap-2.5 transition-colors ${i <= stage ? "text-ink" : "text-ink/35"}`}>
                  {i < stage ? (
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-500" aria-hidden />
                  ) : i === stage ? (
                    <Spinner className="h-4 w-4 shrink-0 text-navy" />
                  ) : (
                    <span className="h-4 w-4 shrink-0 rounded-full border-2 border-current" aria-hidden />
                  )}
                  {s.replace("…", "")}
                </li>
              ))}
            </ol>
          </div>
        ) : (
          <>
            <div
              {...getRootProps()}
              className={`group cursor-pointer rounded-2xl border-2 border-dashed p-12 text-center transition ${
                isDragActive ? "scale-[1.01] border-navy bg-navy/5" : "border-ink/15 hover:border-navy/40 hover:bg-paper/60"
              }`}
            >
              <input {...getInputProps()} aria-label="Choose a document" />
              <span className="mx-auto grid h-16 w-16 place-items-center rounded-2xl bg-navy text-on-navy shadow-lg shadow-navy/25 transition group-hover:-translate-y-1">
                <Upload className="h-7 w-7" aria-hidden />
              </span>
              <p className="mt-5 text-lg font-semibold">{isDragActive ? "Drop it here" : "Drop a file here, or click to browse"}</p>
              <div className="mt-3 flex flex-wrap justify-center gap-1.5">
                {[".pdf", ".docx", ".txt", ".png", ".jpg"].map((x) => (
                  <span key={x} className="rounded-md bg-sand/70 px-2 py-0.5 font-mono text-xs text-ink/60">{x}</span>
                ))}
              </div>
            </div>

            {file && (
              <div className="mt-4 flex animate-fade-up items-center justify-between gap-3 rounded-xl border border-sand bg-paper/70 px-4 py-3 text-sm">
                <span className="flex min-w-0 items-center gap-3">
                  <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-navy/10 text-navy">
                    <FileText className="h-4 w-4" aria-hidden />
                  </span>
                  <span className="min-w-0">
                    <span className="block truncate font-semibold">{file.name}</span>
                    <span className="text-xs text-ink/50">{(file.size / 1024 / 1024).toFixed(2)} MB</span>
                  </span>
                </span>
                <button onClick={() => setFile(null)} aria-label="Remove file" className="rounded-lg p-2 text-ink/50 transition hover:bg-sand hover:text-ink">
                  <X className="h-4 w-4" />
                </button>
              </div>
            )}

            <button
              onClick={start}
              disabled={!file}
              className="btn-primary mt-6 w-full"
            >
              Analyse
            </button>
          </>
        )}

        {error && (
          <p className="mt-4 flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800 dark:border-red-500/30 dark:bg-red-500/10 dark:text-red-200" role="alert">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden /> {error}
          </p>
        )}
      </div>
      <p className="mt-4 flex items-center justify-center gap-1.5 text-xs text-ink/50">
        <Lock className="h-3.5 w-3.5" aria-hidden />
        Your file is processed and not stored. Only the report is saved, privately, to your account.
      </p>
    </div>
  );
}
