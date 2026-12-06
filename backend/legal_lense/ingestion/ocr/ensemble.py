"""Run several OCR engines on a page and keep the most trustworthy reading.

Strategy "best": every available engine reads the page and the result with the
highest mean word confidence wins. Confidence scales differ a little between
engines, so a result also has to contain a reasonable amount of text to win.
Strategy "first": engines are tried in order and the first usable result is
returned, which is faster when only one good engine is installed.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from PIL import Image

from .base import OcrEngine, OcrResult
from .engines import ENGINES

log = logging.getLogger(__name__)


class NoOcrEngineError(RuntimeError):
    """A scanned page needs OCR but no engine is installed."""


class MultiEngineOCR:
    def __init__(self, engines: Sequence[OcrEngine], strategy: str = "best"):
        if strategy not in {"best", "first"}:
            raise ValueError("strategy must be 'best' or 'first'")
        self.engines = [e for e in engines if e.available()]
        self.strategy = strategy

    @property
    def names(self) -> list[str]:
        return [e.name for e in self.engines]

    def recognize(self, image: Image.Image) -> OcrResult:
        if not self.engines:
            raise NoOcrEngineError(
                "This document is scanned and needs OCR, but no OCR engine is installed. "
                "Install Tesseract (apt install tesseract-ocr) or the optional DocTR/PaddleOCR extras."
            )
        results: list[OcrResult] = []
        for engine in self.engines:
            try:
                result = engine.recognize(image)
            except Exception:  # one broken engine must not sink the page
                log.exception("OCR engine %s failed", engine.name)
                continue
            if result.usable:
                if self.strategy == "first":
                    return result
                results.append(result)
        if not results:
            return OcrResult(text="", confidence=0.0, engine="none")
        return pick_best(results)


def pick_best(results: Sequence[OcrResult]) -> OcrResult:
    """Highest confidence wins, but a result with far less text than the longest is skipped.

    An engine that confidently reads three words of a full page is worse than one
    that reads the whole page at slightly lower confidence.
    """
    longest = max(len(r.text) for r in results)
    eligible = [r for r in results if len(r.text) >= 0.6 * longest] or list(results)
    return max(eligible, key=lambda r: r.confidence)


def build_ocr(names: Sequence[str], strategy: str = "best") -> MultiEngineOCR:
    engines = []
    for name in names:
        cls = ENGINES.get(name.lower())
        if cls is None:
            log.warning("Unknown OCR engine '%s' ignored", name)
            continue
        engines.append(cls())
    return MultiEngineOCR(engines, strategy=strategy)
