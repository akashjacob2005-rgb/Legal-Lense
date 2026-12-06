"""Split a legal document into clauses.

Contracts are written in numbered or titled sections, so headings are the
natural boundaries: "7. Termination", "Section 4.2", "ARTICLE IX", "CONFIDENTIALITY".
When a document has no headings, paragraphs are used instead, and very long
blocks are cut at sentence boundaries so each clause stays small enough to embed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

MAX_CLAUSE_CHARS = 1500

_NUMBERED = re.compile(
    r"^(?:(?:section|clause|article)\s+)?(?:\d{1,2}(?:\.\d{1,2}){0,3}|[IVXLC]{1,6})[.):]?\s+[A-Z]",
    re.IGNORECASE,
)
_KEYWORD_HEADING = re.compile(r"^(?:section|clause|article|schedule|annex|appendix)\s+[\w.]+\b", re.IGNORECASE)
_CAPS_HEADING = re.compile(r"^[A-Z][A-Z0-9 ,&'/\-]{3,70}:?$")
_SENTENCE_END = re.compile(r"(?<=[.;:!?])\s+(?=[A-Z(\"'])")


@dataclass(frozen=True)
class Clause:
    index: int
    heading: str | None
    text: str

    @property
    def label(self) -> str:
        return self.heading or self.text[:60]


def _is_heading(line: str) -> bool:
    if not line or len(line) > 120:
        return False
    if _NUMBERED.match(line) or _KEYWORD_HEADING.match(line):
        return True
    # An all-caps line is a heading; a shouted sentence ending in a period is not.
    return bool(_CAPS_HEADING.match(line)) and not line.endswith(".") and len(line.split()) <= 10


def _heading_text(line: str) -> str:
    """For "7. Termination. Either party may..." keep only "7. Termination"."""
    head = re.split(r"(?<=[a-z])\.\s", line, maxsplit=1)[0]
    return head[:80].rstrip(" .:")


def _split_long(text: str) -> list[str]:
    if len(text) <= MAX_CLAUSE_CHARS:
        return [text]
    parts: list[str] = []
    current = ""
    for sentence in _SENTENCE_END.split(text):
        if current and len(current) + len(sentence) + 1 > MAX_CLAUSE_CHARS:
            parts.append(current.strip())
            current = sentence
        else:
            current = f"{current} {sentence}" if current else sentence
    if current.strip():
        parts.append(current.strip())
    return parts


def segment_clauses(text: str) -> list[Clause]:
    lines = [line.strip() for line in text.split("\n")]
    blocks: list[tuple[str | None, list[str]]] = []
    heading_count = sum(1 for line in lines if _is_heading(line))

    if heading_count >= 2:
        current: tuple[str | None, list[str]] = (None, [])
        for line in lines:
            if _is_heading(line):
                if current[1] or current[0]:
                    blocks.append(current)
                current = (_heading_text(line), [line])
            elif line:
                current[1].append(line)
        blocks.append(current)
    else:
        for para in re.split(r"\n\s*\n", text):
            para_lines = [line.strip() for line in para.split("\n") if line.strip()]
            if para_lines:
                blocks.append((None, para_lines))

    clauses: list[Clause] = []
    for heading, block_lines in blocks:
        body = " ".join(block_lines).strip()
        if not body:
            continue
        for part in _split_long(body):
            clauses.append(Clause(index=len(clauses), heading=heading, text=part))
    return clauses
