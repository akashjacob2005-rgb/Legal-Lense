"""Check that every clause the agents quote really exists in the document.

LLMs paraphrase, merge sentences and sometimes invent clauses outright. A risk
the user cannot find in their own contract is worse than no risk at all, so each
quote is matched against the source clauses; quotes that cannot be found are
dropped and counted, and verified ones are linked to the clause they came from.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from difflib import SequenceMatcher

from .nlp.clauses import Clause
from .schemas import RiskClause

MATCH_THRESHOLD = 0.85  # share of the quote's characters that must appear, in order, in one clause

_MARKER = re.compile(r"\[C\d+\]\s*")
_PUNCT = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-"})


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_PUNCT)
    text = _MARKER.sub("", text)
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text.strip(" .\"'")


def match_quote(quote: str, clauses: Sequence[Clause]) -> tuple[int | None, float]:
    """Return (clause index, match ratio) for the clause that best contains the quote."""
    q = normalise(quote)
    if len(q) < 12:  # too short to be a meaningful citation
        return None, 0.0
    best_index, best_ratio = None, 0.0
    for clause in clauses:
        c = normalise(clause.text)
        if q in c:
            return clause.index, 1.0
        matched = sum(block.size for block in SequenceMatcher(None, q, c, autojunk=False).get_matching_blocks())
        ratio = matched / len(q)
        if ratio > best_ratio:
            best_index, best_ratio = clause.index, ratio
    return best_index, best_ratio


def verify_risks(
    risks: Sequence[RiskClause], clauses: Sequence[Clause], categories: dict[int, str] | None = None
) -> tuple[list[RiskClause], int]:
    """Keep only risks whose quote is found in the document. Returns (kept, removed_count)."""
    kept: list[RiskClause] = []
    seen: set[str] = set()
    removed = 0
    for risk in risks:
        index, ratio = match_quote(risk.quote, clauses)
        key = normalise(risk.quote)
        if index is None or ratio < MATCH_THRESHOLD:
            removed += 1
            continue
        if key in seen:  # the same clause flagged twice by different agents
            continue
        seen.add(key)
        kept.append(risk.model_copy(update={
            "quote": _MARKER.sub("", risk.quote).strip(),
            "verified": True,
            "clause_index": index,
            "category": (categories or {}).get(index),
        }))
    return kept, removed
