"""The end-to-end pipeline: upload bytes in, verified report out.

    validate ─► extract (text layer / multi-engine OCR) ─► segment clauses
      ─► tag clauses (LegalBERT / keywords) ─► build agent context
      ─► 4-agent CrewAI workflow (Gemini) ─► verify quotes ─► compute risk score ─► store
"""

from __future__ import annotations

import hashlib
import logging
import time
import uuid
from datetime import UTC, datetime

from .agents import AnalysisRunner
from .grounding import verify_risks
from .ingestion import extract_document
from .ingestion.ocr import MultiEngineOCR
from .nlp import ClauseTagger, build_context, segment_clauses
from .risk import risk_band, risk_score
from .schemas import AnalysisResult, Diagnostics, PageInfo
from .storage import DocumentStore

log = logging.getLogger(__name__)


class EmptyDocumentError(ValueError):
    """No readable text could be found in the file."""


class Pipeline:
    def __init__(
        self,
        *,
        ocr: MultiEngineOCR,
        tagger: ClauseTagger,
        runner: AnalysisRunner,
        store: DocumentStore | None = None,
        context_budget_chars: int = 120_000,
        ocr_min_chars_per_page: int = 40,
        ocr_dpi: int = 300,
        max_pages: int = 200,
    ):
        self.ocr = ocr
        self.tagger = tagger
        self.runner = runner
        self.store = store
        self.context_budget_chars = context_budget_chars
        self.ocr_min_chars_per_page = ocr_min_chars_per_page
        self.ocr_dpi = ocr_dpi
        self.max_pages = max_pages

    def analyze(self, data: bytes, filename: str, *, use_cache: bool = True, user_id: str = "") -> AnalysisResult:
        sha256 = hashlib.sha256(data).hexdigest()
        if use_cache and self.store:
            cached = self.store.find_by_hash(sha256, self.runner.model_name, user_id)
            if cached:
                log.info("Cache hit for %s", filename)
                return cached.model_copy(update={"cached": True})

        timings: dict[str, int] = {}
        start = time.perf_counter()

        def lap(name: str, since: float) -> float:
            now = time.perf_counter()
            timings[name] = round((now - since) * 1000)
            return now

        t = start
        doc = extract_document(data, filename, self.ocr, min_chars_per_page=self.ocr_min_chars_per_page,
                               dpi=self.ocr_dpi, max_pages=self.max_pages)
        if len(doc.text.strip()) < 50:
            raise EmptyDocumentError("No readable text was found in this file. If it is a photo, try a clearer scan.")
        t = lap("extract", t)

        clauses = segment_clauses(doc.text)
        tags = self.tagger.tag(clauses)
        context, truncated = build_context(clauses, tags, self.context_budget_chars)
        t = lap("nlp", t)

        report, usage = self.runner.run(context)
        t = lap("agents", t)

        categories = {tag.index: tag.category for tag in tags}
        risks, removed = verify_risks(report.risks, clauses, categories)
        if removed:
            log.warning("Dropped %d risk quote(s) not found in the document", removed)
        report = report.model_copy(update={"risks": risks})
        score = risk_score(risks)
        lap("verify", t)
        timings["total"] = round((time.perf_counter() - start) * 1000)

        result = AnalysisResult(
            id=uuid.uuid4().hex,
            filename=filename,
            sha256=sha256,
            created_at=datetime.now(UTC).isoformat(timespec="seconds"),
            risk_score=score,
            risk_band=risk_band(score),
            report=report,
            diagnostics=Diagnostics(
                pages=[PageInfo(number=p.number, source=p.source, engine=p.engine, confidence=p.confidence,
                                chars=len(p.text)) for p in doc.pages],
                ocr_pages=doc.ocr_pages,
                clause_count=len(clauses),
                clause_tags=tags,
                context_truncated=truncated,
                tagger=self.tagger.method,
                model=self.runner.model_name,
                timings_ms=timings,
                usage=usage,
                unverified_quotes_removed=removed,
            ),
        )
        if self.store:
            self.store.save(result, user_id)
        return result
