"""Command-line interface.

    python -m legal_lense analyze contract.pdf          # print the report
    python -m legal_lense analyze contract.pdf --json   # full JSON result
    python -m legal_lense extract scan.pdf              # text + OCR diagnostics only, no LLM
    python -m legal_lense serve                         # run the API on :8000
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from .config import Settings


def _print_report(result) -> None:
    r = result.report
    print(f"\n{r.title}\nRisk score: {result.risk_score}/100 ({result.risk_band})\n")
    print(f"Bottom line: {r.bottom_line}\n")
    print("Key points:")
    for point in r.summary.key_points:
        print(f"  - {point}")
    if r.risks:
        print("\nRisky clauses:")
        for risk in r.risks:
            print(f"  [{risk.severity.value}] {risk.risk_type.value}: \"{risk.quote}\"\n      {risk.explanation}")
    print(f"\n{result.disclaimer}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="legal_lense")
    sub = parser.add_subparsers(dest="command", required=True)
    a = sub.add_parser("analyze", help="analyse a document with the four agents")
    a.add_argument("file", type=Path)
    a.add_argument("--json", action="store_true")
    a.add_argument("--refresh", action="store_true", help="ignore the cache")
    e = sub.add_parser("extract", help="extract text only (no LLM)")
    e.add_argument("file", type=Path)
    s = sub.add_parser("serve", help="run the API server")
    s.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    settings = Settings.from_env()

    if args.command == "serve":
        import uvicorn

        from .api import create_app

        uvicorn.run(create_app(settings), host="0.0.0.0", port=args.port)
        return 0

    data = args.file.read_bytes()
    if args.command == "extract":
        from .ingestion import extract_document
        from .ingestion.ocr import build_ocr

        doc = extract_document(data, args.file.name, build_ocr(settings.ocr_engines, settings.ocr_strategy),
                               min_chars_per_page=settings.ocr_min_chars_per_page, dpi=settings.ocr_dpi)
        for page in doc.pages:
            conf = f", confidence {page.confidence:.2f}" if page.confidence is not None else ""
            print(f"--- page {page.number} ({page.source}{', ' + page.engine if page.engine else ''}{conf})")
            print(page.text)
        return 0

    from .factory import build_pipeline

    result = build_pipeline(settings).analyze(data, args.file.name, use_cache=not args.refresh)
    if args.json:
        print(json.dumps(result.model_dump(mode="json"), indent=2))
    else:
        _print_report(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
