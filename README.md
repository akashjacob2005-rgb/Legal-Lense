<<<<<<< HEAD
# Legal Lense

**Agentic AI that turns legal documents into plain-language, risk-checked reports.**

Upload a contract (PDF, Word, text, or a photo of a printed page). Four CrewAI agents running on Gemini
summarise it, explain the legal terms, interpret it in plain English, flag the risky clauses, and compose one
report. Every clause the AI quotes is checked against the original document before you see it.

![Report view](docs/screenshots/report.png)
<sub>Report view, rendered from the sample contract in `samples/`. The agent output in this screenshot is illustrative demo data.</sub>

---

## What makes it different

| | |
|---|---|
| **4-agent workflow** | Summarizer, terminology explainer and plain-language interpreter run **in parallel**; a response composer merges their structured outputs. |
| **Reads scanned documents** | Pages without a text layer are rendered and read by **Tesseract, DocTR and PaddleOCR**; the most confident full reading wins. Typed and scanned pages in one PDF are handled page by page. |
| **Understands contract structure** | The document is split into clauses and each one is tagged (liability, termination, auto-renewal, payment, IP…) with **LegalBERT** embeddings plus keyword rules. |
| **Checks its own quotes** | Each risky clause the LLM quotes is fuzzy-matched against the document. Quotes that are not really there are **dropped and counted**, so users never see an invented clause. |
| **Explainable risk score** | The 0–100 score is computed from verified clauses and their severity, not guessed by the LLM, so the same document always gets the same score. |
| **Production basics** | FastAPI, structured Pydantic outputs, SQLite cache by file hash, upload validation by magic bytes, prompt-injection guard, Docker, CI, 60+ tests. |

---

## Architecture

```mermaid
flowchart LR
    U[Upload<br/>PDF · DOCX · TXT · image] --> V[Validate<br/>magic bytes, size]
    V --> X{Text layer?}
    X -- yes --> T[pdfplumber]
    X -- "no (scanned)" --> O[Multi-engine OCR<br/>Tesseract · DocTR · PaddleOCR]
    T --> S[Clause segmentation]
    O --> S
    S --> L[Clause tagging<br/>LegalBERT + keywords]
    L --> C[Context builder<br/>keeps high-risk clauses if too long]
    C --> A1[Summarizer]
    C --> A2[Terminology explainer]
    C --> A3[Plain-language interpreter<br/>+ risk review]
    A1 --> CO[Response composer]
    A2 --> CO
    A3 --> CO
    CO --> G[Grounding check<br/>drop unverified quotes]
    G --> R[Risk score]
    R --> DB[(SQLite)]
    R --> UI[React report]
```

### Design decisions

- **Parallel agents, not a chain.** The first three agents only need the document, not each other's output,
  so they run as async CrewAI tasks. My research on multi-agent pipelines found that sequential chains get
  slower with each agent and later agents tend to reinforce earlier mistakes; running the independent agents in
  parallel avoids both.
- **Structured output everywhere.** Each task returns a Pydantic model (`output_pydantic`), so the API never
  parses free text. If the composer fails, the three validated outputs are merged deterministically.
- **Grounding over trust.** LLMs paraphrase and occasionally invent clauses. A quote must match a source clause
  (≥ 85% of its characters, in order, after normalising quotes and whitespace) or it is removed.
- **Computed score.** `score = 100 × (1 − Π(1 − wᵢ))` with w = 0.30 / 0.12 / 0.04 for High / Medium / Low.
  One High risk gives 30, two give 51, three give 66: diminishing returns, bounded at 100, reproducible.
- **Hybrid tagging.** LegalBERT was pre-trained on legislation and contracts, but it is not a sentence-similarity
  model and it is a 440 MB download. Strong keyword evidence decides first; LegalBERT decides the rest. Without
  the ML extras installed, keyword tagging keeps the app working.
- **Long documents.** Gemini Flash has a very long context window, so most contracts go in whole. Above the
  budget, clauses are kept in order of risk priority, so liability and termination clauses are never cut.
- **Prompt injection.** The document is wrapped in delimiters and every agent is told it is data, not instructions.

---

## Quick start

You need a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

### Docker (recommended)

```bash
cp backend/.env.example backend/.env      # then add your GEMINI_API_KEY
docker compose up --build                 # http://localhost:8000
WITH_ML=true docker compose up --build    # also installs LegalBERT, DocTR, PaddleOCR (large image)
```

### Local development

```bash
# Backend (Python 3.11+, Tesseract: `brew install tesseract` or `apt install tesseract-ocr`)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt          # add requirements-ml.txt for LegalBERT/DocTR/PaddleOCR
cp .env.example .env                         # add GEMINI_API_KEY
python -m legal_lense serve                  # http://localhost:8000/docs

# Frontend (Node 20+), in a second terminal
cd frontend
npm install
npm run dev                                  # http://localhost:5173, proxies /api to :8000
```

### Command line

```bash
python -m legal_lense extract scan.pdf             # text + OCR diagnostics, no LLM call
python -m legal_lense analyze contract.pdf         # readable report
python -m legal_lense analyze contract.pdf --json  # full JSON
```

---

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/health` | Status, model, available OCR engines, tagger |
| `POST` | `/api/analyze` | Multipart field `document`. `?refresh=true` bypasses the cache |
| `GET` | `/api/documents` | Past reports, newest first |
| `GET` | `/api/documents/{id}` | One report |
| `DELETE` | `/api/documents/{id}` | Delete a report |

Errors: `400` unsupported or mismatched file, `413` too large, `422` no readable text, `502` LLM unavailable.
Interactive docs at `/docs`.

---

## Tests

```bash
cd backend && pytest
```

60+ tests cover file validation, text-layer and OCR extraction (including real Tesseract on a generated scanned
PDF), OCR engine selection, clause segmentation and tagging, context truncation, quote grounding, risk scoring,
the SQLite cache, the full pipeline with a fake agent runner, and the API. CI runs ruff, pytest, the frontend
lint and build, and a Docker build on every push.

---

## Project structure

```
backend/legal_lense/
  agents/        prompts.py (roles and tasks), runner.py (CrewAI + Gemini)
  ingestion/     validation, extraction, ocr/ (Tesseract, DocTR, PaddleOCR, ensemble)
  nlp/           clause segmentation, LegalBERT tagger, context builder
  grounding.py   quote verification
  risk.py        risk score
  pipeline.py    end-to-end orchestration
  storage.py     SQLite cache and history
  api.py         FastAPI app
frontend/src/    React 19 + Tailwind 4: sign-in, upload, report, history, account; light and dark themes
```

## Configuration

All settings are environment variables; see [`backend/.env.example`](backend/.env.example). Key ones:
`GEMINI_API_KEY`, `GEMINI_MODEL` (default `gemini-2.5-flash`), `OCR_ENGINES`, `OCR_STRATEGY` (`best`/`first`),
`USE_LEGALBERT`, `CONTEXT_BUDGET_CHARS`, `MAX_UPLOAD_MB`.

## Accounts

Analysing documents and viewing reports require an account, and each user sees only their own reports.
Sign up, sign in (username or email), "keep me signed in", forgot/reset password and change password are built in.

- Passwords are hashed with scrypt; sessions are random tokens in an HttpOnly, SameSite=Lax cookie, stored hashed.
- Failed sign-ins are rate-limited; a password reset or change signs out the account's other sessions.
- Reports saved before accounts existed are given to the first account created.
- **Password reset email is not wired up yet.** The reset link is printed in the backend log. For local use,
  set `AUTH_DEV_RESET_LINKS=true` to also show it on the "forgot password" page. Set `COOKIE_SECURE=true` behind HTTPS.

## Limitations

- Not legal advice. The tool can miss or misread clauses; the report says so on every page.
- Severity labels come from the LLM; only the score's arithmetic is deterministic.
- Grounding proves a quote exists in the document, not that the explanation of it is correct.
- English documents only. OCR quality depends on scan quality.
- Uploaded files are processed in memory and not stored; reports are stored per user in SQLite.
- Password-reset emails are not sent yet (the link goes to the server log), and the sign-in rate limit is in memory,
  so it resets on restart and is per process.

## Roadmap

- An evaluation set of annotated contracts to measure risk-detection precision and recall
- Chunked map-reduce summarisation for very long documents
- Clause-level Q&A over a document (RAG)
- Sending password-reset emails (SMTP or a mail API)

## License

MIT © Akash J
=======
# Legal-Lense
>>>>>>> 4780a980600628813234bdffc7a3b7cff269e1c1
