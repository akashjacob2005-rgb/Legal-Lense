"""Turn an uploaded file into clean text, page by page.

PDF pages are read from their text layer first. A page with almost no text is
almost always a scan, so it is rendered to an image and sent through OCR. Mixed
documents (a typed contract with a scanned signature page) are handled page by
page instead of all-or-nothing.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from io import BytesIO

from PIL import Image

from .ocr import MultiEngineOCR
from .validation import UnsupportedFileError, detect_kind

log = logging.getLogger(__name__)


class TooManyPagesError(ValueError):
    pass


@dataclass
class PageText:
    number: int
    text: str
    source: str  # "text-layer" | "ocr" | "docx" | "txt" | "image"
    engine: str | None = None
    confidence: float | None = None


@dataclass
class ExtractedDocument:
    kind: str
    pages: list[PageText] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n\n".join(p.text for p in self.pages if p.text.strip())

    @property
    def ocr_pages(self) -> int:
        return sum(1 for p in self.pages if p.source in {"ocr", "image"})


def extract_document(
    data: bytes,
    filename: str,
    ocr: MultiEngineOCR,
    *,
    min_chars_per_page: int = 40,
    dpi: int = 300,
    max_pages: int = 200,
) -> ExtractedDocument:
    kind = detect_kind(data, filename)
    if kind == "pdf":
        doc = _extract_pdf(data, ocr, min_chars_per_page, dpi, max_pages)
    elif kind == "docx":
        doc = ExtractedDocument("docx", [PageText(1, _extract_docx(data), "docx")])
    elif kind == "txt":
        doc = ExtractedDocument("txt", [PageText(1, _decode_text(data), "txt")])
    elif kind == "image":
        result = ocr.recognize(Image.open(BytesIO(data)))
        doc = ExtractedDocument("image", [PageText(1, result.text, "image", result.engine, result.confidence)])
    else:  # pragma: no cover - detect_kind only returns the kinds above
        raise UnsupportedFileError(kind)

    for page in doc.pages:
        page.text = clean_text(page.text)
    return doc


def _extract_pdf(data: bytes, ocr: MultiEngineOCR, min_chars: int, dpi: int, max_pages: int) -> ExtractedDocument:
    import pdfplumber

    doc = ExtractedDocument("pdf")
    with pdfplumber.open(BytesIO(data)) as pdf:
        if len(pdf.pages) > max_pages:
            raise TooManyPagesError(f"The PDF has {len(pdf.pages)} pages; the limit is {max_pages}.")
        scanned: list[int] = []
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            doc.pages.append(PageText(i + 1, text, "text-layer"))
            if len(text.strip()) < min_chars:
                scanned.append(i)

    if scanned:
        log.info("OCR needed for %d of %d pages", len(scanned), len(doc.pages))
        for i, image in _render_pages(data, scanned, dpi):
            result = ocr.recognize(image)
            if len(result.text.strip()) > len(doc.pages[i].text.strip()):
                doc.pages[i] = PageText(i + 1, result.text, "ocr", result.engine, round(result.confidence, 3))
    return doc


def _render_pages(data: bytes, indices: list[int], dpi: int):
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(data)
    try:
        for i in indices:
            page = pdf[i]
            yield i, page.render(scale=dpi / 72).to_pil()
            page.close()
    finally:
        pdf.close()


def _extract_docx(data: bytes) -> str:
    from docx import Document

    document = Document(BytesIO(data))
    parts = [p.text for p in document.paragraphs if p.text.strip()]
    for table in document.tables:  # contracts often keep payment schedules in tables
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(dict.fromkeys(cells)))  # merged cells repeat; dedupe in order
    return "\n".join(parts)


def _decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-16", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")  # pragma: no cover - latin-1 never fails


_HYPHEN_BREAK = re.compile(r"(\w)-\n(\w)")
_SPACES = re.compile(r"[ \t ]+")
_MANY_NEWLINES = re.compile(r"\n{3,}")


def clean_text(text: str) -> str:
    """Join words hyphenated across lines, collapse spacing, keep paragraph breaks."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _HYPHEN_BREAK.sub(r"\1\2", text)
    text = "\n".join(_SPACES.sub(" ", line).strip() for line in text.split("\n"))
    return _MANY_NEWLINES.sub("\n\n", text).strip()
