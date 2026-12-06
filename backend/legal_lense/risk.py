"""Turn verified risk clauses into a 0-100 document risk score.

The score is computed, not asked of the LLM. A model asked for "a number from
0 to 100" gives different numbers for the same contract on different runs and
cannot explain them. Here every verified risk adds to the score with diminishing
returns, like independent chances of something going wrong:

    score = 100 * (1 - product(1 - w_i))   with w = 0.30 (High), 0.12 (Medium), 0.04 (Low)

One High risk gives 30, two give 51, three give 66; ten Low risks give 34.
The same risks always produce the same score, and the score can be explained.
"""

from __future__ import annotations

from collections.abc import Iterable

from .schemas import RiskClause, Severity

WEIGHTS = {Severity.HIGH: 0.30, Severity.MEDIUM: 0.12, Severity.LOW: 0.04}
BANDS = ((40, "Low"), (60, "Caution"), (101, "High"))


def risk_score(risks: Iterable[RiskClause]) -> int:
    survive = 1.0
    for risk in risks:
        survive *= 1.0 - WEIGHTS[risk.severity]
    return round(100 * (1.0 - survive))


def risk_band(score: int) -> str:
    for upper, label in BANDS:
        if score < upper:
            return label
    return BANDS[-1][1]  # pragma: no cover
