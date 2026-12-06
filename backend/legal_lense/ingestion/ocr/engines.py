"""The three OCR engines. Each is optional: a missing library just makes it unavailable.

- Tesseract: classic LSTM engine, fast on clean scans, needs the `tesseract` binary.
- DocTR: deep-learning detection + recognition, better on photographed or noisy pages.
- PaddleOCR: strong on skewed layouts and mixed fonts, with angle classification.
"""

from __future__ import annotations

import importlib.util
import logging
import shutil
from functools import cached_property

import numpy as np
from PIL import Image

from .base import OcrResult

log = logging.getLogger(__name__)


def _mean(values: list[float]) -> float:
    return float(sum(values) / len(values)) if values else 0.0


class TesseractEngine:
    name = "tesseract"

    def available(self) -> bool:
        return importlib.util.find_spec("pytesseract") is not None and shutil.which("tesseract") is not None

    def recognize(self, image: Image.Image) -> OcrResult:
        import pytesseract

        data = pytesseract.image_to_data(image.convert("L"), output_type=pytesseract.Output.DICT)
        lines: dict[tuple[int, int, int], list[str]] = {}
        confidences: list[float] = []
        for i, word in enumerate(data["text"]):
            conf = float(data["conf"][i])
            if not word.strip() or conf < 0:
                continue
            key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
            lines.setdefault(key, []).append(word)
            confidences.append(conf / 100.0)
        text = "\n".join(" ".join(words) for _, words in sorted(lines.items()))
        return OcrResult(text=text, confidence=_mean(confidences), engine=self.name)


class DoctrEngine:
    name = "doctr"

    def available(self) -> bool:
        return importlib.util.find_spec("doctr") is not None

    @cached_property
    def _model(self):
        from doctr.models import ocr_predictor

        return ocr_predictor(pretrained=True)

    def recognize(self, image: Image.Image) -> OcrResult:
        page = np.asarray(image.convert("RGB"))
        result = self._model([page])
        lines: list[str] = []
        confidences: list[float] = []
        for block in result.pages[0].blocks:
            for line in block.lines:
                words = [w.value for w in line.words]
                confidences.extend(float(w.confidence) for w in line.words)
                if words:
                    lines.append(" ".join(words))
        return OcrResult(text="\n".join(lines), confidence=_mean(confidences), engine=self.name)


class PaddleEngine:
    name = "paddleocr"

    def available(self) -> bool:
        return importlib.util.find_spec("paddleocr") is not None

    @cached_property
    def _model(self):
        from paddleocr import PaddleOCR

        try:  # PaddleOCR 3.x
            return PaddleOCR(lang="en", use_textline_orientation=True)
        except TypeError:  # PaddleOCR 2.x
            return PaddleOCR(lang="en", use_angle_cls=True, show_log=False)

    def recognize(self, image: Image.Image) -> OcrResult:
        page = np.asarray(image.convert("RGB"))
        texts: list[str] = []
        scores: list[float] = []
        if hasattr(self._model, "predict"):  # 3.x returns dict-like results
            for res in self._model.predict(page):
                texts.extend(res.get("rec_texts", []))
                scores.extend(float(s) for s in res.get("rec_scores", []))
        else:  # 2.x: [[ [box, (text, score)], ... ]]
            for line in (self._model.ocr(page, cls=True) or [[]])[0] or []:
                text, score = line[1]
                texts.append(text)
                scores.append(float(score))
        return OcrResult(text="\n".join(texts), confidence=_mean(scores), engine=self.name)


ENGINES = {cls.name: cls for cls in (TesseractEngine, DoctrEngine, PaddleEngine)}
