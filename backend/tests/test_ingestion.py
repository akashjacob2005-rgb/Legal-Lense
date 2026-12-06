import pytest
from conftest import CONTRACT, needs_tesseract

from legal_lense.ingestion import UnsupportedFileError, detect_kind, extract_document
from legal_lense.ingestion.extract import TooManyPagesError, clean_text
from legal_lense.ingestion.ocr import MultiEngineOCR, OcrResult, build_ocr
from legal_lense.ingestion.ocr.ensemble import NoOcrEngineError, pick_best


class StubEngine:
    def __init__(self, name, text, confidence, available=True, fails=False):
        self.name, self._text, self._conf, self._available, self._fails = name, text, confidence, available, fails

    def available(self):
        return self._available

    def recognize(self, image):
        if self._fails:
            raise RuntimeError("engine crashed")
        return OcrResult(self._text, self._conf, self.name)


# --- validation -------------------------------------------------------------


def test_detects_real_types(text_pdf, docx_bytes, scanned_png):
    assert detect_kind(text_pdf, "a.pdf") == "pdf"
    assert detect_kind(docx_bytes, "a.docx") == "docx"
    assert detect_kind(scanned_png, "a.png") == "image"
    assert detect_kind(b"hello world", "a.txt") == "txt"


@pytest.mark.parametrize(
    ("data", "name"),
    [(b"MZ\x90\x00 not a pdf", "contract.pdf"), (b"%PDF-1.7", "contract.exe"), (b"", "a.txt"),
     (b"PK\x03\x04garbage", "a.docx"), (b"\x00\x01\x02binary", "a.txt")],
)
def test_rejects_mismatched_or_unsupported(data, name):
    with pytest.raises(UnsupportedFileError):
        detect_kind(data, name)


# --- extraction ---------------------------------------------------------------

NO_OCR = MultiEngineOCR([])


def test_text_pdf_uses_text_layer_without_ocr(text_pdf):
    doc = extract_document(text_pdf, "contract.pdf", NO_OCR)
    assert doc.ocr_pages == 0
    assert all(p.source == "text-layer" for p in doc.pages)
    assert "automatically renews" in doc.text


def test_docx_includes_tables(docx_bytes):
    doc = extract_document(docx_bytes, "contract.docx", NO_OCR)
    assert "Limitation of Liability" in doc.text
    assert "Monthly fee | INR 5,000" in doc.text


def test_txt_with_bom():
    doc = extract_document("﻿1. Parties\nAcme and Rahul.".encode(), "c.txt", NO_OCR)
    assert doc.text.startswith("1. Parties")


def test_scanned_pdf_without_engine_raises(scanned_pdf):
    with pytest.raises(NoOcrEngineError):
        extract_document(scanned_pdf, "scan.pdf", NO_OCR)


def test_scanned_pdf_routes_to_ocr(scanned_pdf):
    ocr = MultiEngineOCR([StubEngine("stub", "The Provider may terminate this Agreement at any time.", 0.9)])
    doc = extract_document(scanned_pdf, "scan.pdf", ocr, dpi=72)
    assert doc.ocr_pages == 1
    assert doc.pages[0].source == "ocr" and doc.pages[0].engine == "stub"


def test_page_limit(text_pdf):
    with pytest.raises(TooManyPagesError):
        extract_document(text_pdf, "a.pdf", NO_OCR, max_pages=0)


def test_clean_text_joins_hyphenated_words():
    assert clean_text("indem-\nnify   the\n\n\n\nProvider") == "indemnify the\n\nProvider"


# --- multi-engine OCR ------------------------------------------------------------


def test_best_strategy_picks_highest_confidence():
    ocr = MultiEngineOCR([StubEngine("a", "the quick brown fox", 0.71), StubEngine("b", "the quick brown fax", 0.93)])
    assert ocr.recognize(None).engine == "b"


def test_best_ignores_confident_but_short_reading():
    long = OcrResult("a full page of contract text " * 10, 0.80, "long")
    short = OcrResult("three words only", 0.99, "short")
    assert pick_best([long, short]).engine == "long"


def test_first_strategy_and_broken_engine_is_skipped():
    ocr = MultiEngineOCR([StubEngine("broken", "", 0, fails=True), StubEngine("ok", "readable text", 0.5),
                          StubEngine("later", "better text", 0.99)], strategy="first")
    assert ocr.recognize(None).engine == "ok"


def test_unavailable_engines_are_dropped():
    ocr = MultiEngineOCR([StubEngine("missing", "x", 1, available=False), StubEngine("here", "x", 1)])
    assert ocr.names == ["here"]


def test_build_ocr_ignores_unknown_names():
    assert "nonsense" not in build_ocr(["nonsense", "tesseract"]).names


@needs_tesseract
def test_real_tesseract_reads_scanned_pdf(scanned_pdf):
    doc = extract_document(scanned_pdf, "scan.pdf", build_ocr(["tesseract"]), dpi=200)
    page = doc.pages[0]
    assert page.source == "ocr" and page.engine == "tesseract"
    assert "terminate this Agreement" in doc.text
    assert page.confidence and page.confidence > 0.6


@needs_tesseract
def test_real_tesseract_reads_image(scanned_png):
    doc = extract_document(scanned_png, "photo.png", build_ocr(["tesseract"]))
    assert "Governing Law" in doc.text


def test_contract_fixture_is_long_enough():
    assert len(CONTRACT) > 500
