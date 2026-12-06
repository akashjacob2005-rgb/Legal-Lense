import { useEffect, useRef, useState } from "react";
import { useDropzone } from "react-dropzone";
import { useNavigate } from "react-router-dom";
import { AlertCircle, FileText, Loader2, Upload, X } from "lucide-react";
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
    <div className="mx-auto max-w-2xl px-5 py-14">
      <h1 className="font-serif text-3xl font-bold text-navy">Analyse a document</h1>
      <p className="mt-2 text-ink/70">PDF, Word, text, or a photo of a printed page. Up to {MAX_MB} MB.</p>

      <div className="mt-8 rounded-2xl border border-sand bg-white p-6 shadow-sm">
        {busy ? (
          <div className="py-10 text-center" role="status" aria-live="polite">
            <Loader2 className="mx-auto h-10 w-10 animate-spin text-navy" aria-hidden />
            <p className="mt-4 font-semibold text-navy">{STAGES[stage]}</p>
            <p className="mt-1 text-sm text-ink/60">This usually takes 20–60 seconds.</p>
            <ol className="mx-auto mt-6 max-w-sm space-y-1 text-left text-sm">
              {STAGES.map((s, i) => (
                <li key={s} className={i <= stage ? "text-navy" : "text-ink/40"}>
                  {i < stage ? "✓" : i === stage ? "•" : "○"} {s.replace("…", "")}
                </li>
              ))}
            </ol>
          </div>
        ) : (
          <>
            <div
              {...getRootProps()}
              className={`cursor-pointer rounded-xl border-2 border-dashed p-10 text-center transition ${
                isDragActive ? "border-navy bg-sand" : "border-ink/20 hover:bg-paper"
              }`}
            >
              <input {...getInputProps()} aria-label="Choose a document" />
              <Upload className="mx-auto h-10 w-10 text-navy" aria-hidden />
              <p className="mt-3 font-semibold">{isDragActive ? "Drop it here" : "Drop a file here, or click to browse"}</p>
              <p className="text-sm text-ink/60">.pdf · .docx · .txt · .png · .jpg</p>
            </div>

            {file && (
              <div className="mt-4 flex items-center justify-between rounded-lg bg-paper px-4 py-3 text-sm">
                <span className="flex items-center gap-2 truncate">
                  <FileText className="h-4 w-4 shrink-0 text-navy" aria-hidden />
                  <span className="truncate">{file.name}</span>
                  <span className="text-ink/50">({(file.size / 1024 / 1024).toFixed(2)} MB)</span>
                </span>
                <button onClick={() => setFile(null)} aria-label="Remove file" className="rounded p-1 hover:bg-sand">
                  <X className="h-4 w-4" />
                </button>
              </div>
            )}

            <button
              onClick={start}
              disabled={!file}
              className="mt-6 w-full rounded-lg bg-navy py-3 font-semibold text-paper transition hover:bg-navy-dark disabled:cursor-not-allowed disabled:bg-ink/30"
            >
              Analyse
            </button>
          </>
        )}

        {error && (
          <p className="mt-4 flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-800" role="alert">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden /> {error}
          </p>
        )}
      </div>
      <p className="mt-4 text-xs text-ink/50">
        Your file is processed to produce the report and is not stored; only the report is saved to your history.
      </p>
    </div>
  );
}
