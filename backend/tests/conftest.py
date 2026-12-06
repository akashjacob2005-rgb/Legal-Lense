from __future__ import annotations

import shutil
import sys
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from legal_lense.schemas import (  # noqa: E402
    ComposedReport,
    LegalTerm,
    RiskClause,
    RiskType,
    Severity,
    SummaryOutput,
)

CONTRACT = """SERVICE AGREEMENT

1. Parties
This Service Agreement is made between Acme Cloud Ltd ("Provider") and Rahul Sharma ("Customer").

2. Term
The term of this Agreement begins on the Effective Date and continues for twelve months.

3. Fees and Payment
The Customer shall pay a monthly fee of INR 5,000. Late payments accrue interest at 4% per month.

4. Automatic Renewal
This Agreement automatically renews for successive twelve month periods unless the Customer cancels at least 90 days before the end of the term.

5. Limitation of Liability
The Provider shall not be liable for any indirect or consequential damages, and its total liability shall not exceed the fees paid in the previous month.

6. Indemnity
The Customer shall indemnify and hold harmless the Provider against all claims arising from the Customer's use of the services.

7. Termination
The Provider may terminate this Agreement at any time without notice. The Customer may terminate only for material breach.

8. Governing Law
This Agreement is governed by the laws of India and disputes shall be resolved by arbitration in Mumbai.
"""

REAL_QUOTE = "The Provider may terminate this Agreement at any time without notice."
FAKE_QUOTE = "The Customer waives all rights to any refund under any circumstances whatsoever."


def has_tesseract() -> bool:
    return shutil.which("tesseract") is not None


needs_tesseract = pytest.mark.skipif(not has_tesseract(), reason="tesseract binary not installed")


@pytest.fixture
def contract_text() -> str:
    return CONTRACT


@pytest.fixture
def text_pdf() -> bytes:
    reportlab = pytest.importorskip("reportlab")  # noqa: F841
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for line in CONTRACT.splitlines():
        for chunk in [line[i : i + 95] for i in range(0, len(line), 95)] or [""]:
            c.drawString(40, y, chunk)
            y -= 14
            if y < 60:
                c.showPage()
                y = 800
    c.save()
    return buf.getvalue()


def _page_image(lines: list[str]) -> Image.Image:
    img = Image.new("RGB", (2480, 3508), "white")  # A4 at 300 dpi
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 44)
    except OSError:
        font = ImageFont.load_default(size=44)
    y = 200
    for line in lines:
        draw.text((180, y), line, fill="black", font=font)
        y += 70
    return img


SCANNED_LINES = [
    "7. Termination",
    "The Provider may terminate this Agreement",
    "at any time without notice.",
    "8. Governing Law",
    "This Agreement is governed by the laws of India.",
]


@pytest.fixture
def scanned_image() -> Image.Image:
    return _page_image(SCANNED_LINES)


@pytest.fixture
def scanned_pdf(scanned_image) -> bytes:
    buf = BytesIO()
    scanned_image.save(buf, format="PDF", resolution=300)
    return buf.getvalue()


@pytest.fixture
def scanned_png(scanned_image) -> bytes:
    buf = BytesIO()
    scanned_image.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def docx_bytes() -> bytes:
    from docx import Document

    d = Document()
    for line in CONTRACT.splitlines():
        if line.strip():
            d.add_paragraph(line)
    table = d.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Monthly fee"
    table.rows[0].cells[1].text = "INR 5,000"
    buf = BytesIO()
    d.save(buf)
    return buf.getvalue()


def make_report(quotes: list[tuple[str, Severity]]) -> ComposedReport:
    return ComposedReport(
        title="Service Agreement between Acme Cloud Ltd and Rahul Sharma",
        bottom_line="The provider can end the contract without notice, but you cannot.",
        summary=SummaryOutput(document_type="Service Agreement", parties=["Acme Cloud Ltd (Provider)",
                              "Rahul Sharma (Customer)"], key_points=["Twelve month term", "INR 5,000 per month"]),
        terms=[LegalTerm(term="Indemnify", meaning="Pay for someone else's losses.", why_it_matters="You cover Acme's legal costs.")],
        plain_english="You pay monthly and the contract renews on its own.",
        risks=[RiskClause(quote=q, risk_type=RiskType.TERMINATION, severity=s, explanation="One-sided.",
                          suggestion="Ask for mutual notice.") for q, s in quotes],
        questions_to_ask=["Can termination require 30 days' notice for both sides?"],
    )


class FakeRunner:
    """Stands in for the four Gemini agents: returns one real and one invented quote."""

    model_name = "fake-model"

    def __init__(self):
        self.calls: list[str] = []

    def run(self, document: str):
        self.calls.append(document)
        report = make_report([(REAL_QUOTE, Severity.HIGH), (FAKE_QUOTE, Severity.HIGH)])
        return report, {"total_tokens": 1234}


@pytest.fixture
def fake_runner() -> FakeRunner:
    return FakeRunner()
