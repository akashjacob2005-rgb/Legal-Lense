"""Build a ready-to-use Pipeline from Settings."""

from __future__ import annotations

from .agents import AnalysisRunner, CrewRunner
from .config import Settings
from .ingestion.ocr import build_ocr
from .nlp import build_tagger
from .pipeline import Pipeline
from .storage import DocumentStore


def build_pipeline(settings: Settings, runner: AnalysisRunner | None = None,
                   store: DocumentStore | None = None) -> Pipeline:
    return Pipeline(
        ocr=build_ocr(settings.ocr_engines, settings.ocr_strategy),
        tagger=build_tagger(settings.use_legalbert, settings.legalbert_model),
        runner=runner or CrewRunner(settings),
        store=store if store is not None else DocumentStore(settings.database_path),
        context_budget_chars=settings.context_budget_chars,
        ocr_min_chars_per_page=settings.ocr_min_chars_per_page,
        ocr_dpi=settings.ocr_dpi,
        max_pages=settings.max_pages,
    )
