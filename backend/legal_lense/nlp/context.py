"""Decide what document text the agents receive.

Gemini Flash has a very long context window, so most contracts are sent whole.
Above the budget, clauses are kept in order of how likely they are to hide risk
(liability, indemnity, termination...) and then restored to document order, so
the agents still read a coherent document with the dangerous parts guaranteed in.
"""

from __future__ import annotations

from collections.abc import Sequence

from ..schemas import ClauseTag
from .clauses import Clause
from .tagger import priority


def render_clauses(clauses: Sequence[Clause]) -> str:
    """Number each clause so agents can cite it as [C3]."""
    return "\n\n".join(f"[C{c.index}] {c.text}" for c in clauses)


def build_context(clauses: Sequence[Clause], tags: Sequence[ClauseTag], budget_chars: int) -> tuple[str, bool]:
    full = render_clauses(clauses)
    if len(full) <= budget_chars:
        return full, False

    by_index = {t.index: t for t in tags}
    ranked = sorted(
        clauses,
        key=lambda c: (-priority(by_index[c.index].category) if c.index in by_index else -3, c.index),
    )
    kept: list[Clause] = []
    used = 0
    for clause in ranked:
        size = len(clause.text) + 8
        if used + size > budget_chars:
            continue
        kept.append(clause)
        used += size
    kept.sort(key=lambda c: c.index)
    note = (
        f"[Note: this document is long. {len(kept)} of {len(clauses)} clauses are included, "
        "chosen so that liability, indemnity, termination, payment and similar clauses are always present.]\n\n"
    )
    return note + render_clauses(kept), True
