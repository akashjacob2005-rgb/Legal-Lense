"""Common interface for OCR engines."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from PIL import Image


@dataclass(frozen=True)
class OcrResult:
    text: str
    confidence: float  # mean word confidence in [0, 1]
    engine: str

    @property
    def usable(self) -> bool:
        return len(self.text.strip()) >= 3


class OcrEngine(Protocol):
    name: str

    def available(self) -> bool:
        """True if the engine's library (and any binary) is installed."""

    def recognize(self, image: Image.Image) -> OcrResult:
        """Read text from one page image."""
