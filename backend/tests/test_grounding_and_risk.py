import pytest
from conftest import FAKE_QUOTE, REAL_QUOTE

from legal_lense.grounding import match_quote, normalise, verify_risks
from legal_lense.nlp import segment_clauses
from legal_lense.risk import risk_band, risk_score
from legal_lense.schemas import RiskClause, RiskType, Severity


def risk(quote, severity=Severity.HIGH):
    return RiskClause(quote=quote, risk_type=RiskType.OTHER, severity=severity, explanation="x", suggestion="y")


def test_exact_quote_is_verified(contract_text):
    clauses = segment_clauses(contract_text)
    index, ratio = match_quote(REAL_QUOTE, clauses)
    assert ratio == 1.0
    assert clauses[index].heading == "7. Termination"


def test_quote_with_typography_and_marker_differences(contract_text):
    clauses = segment_clauses(contract_text)
    variant = "[C7] The Provider may terminate this Agreement at any time without notice"
    assert match_quote(variant, clauses)[1] == 1.0
    curly = "The Customer shall indemnify and hold harmless the Provider against all claims arising from the Customer’s use"
    assert match_quote(curly, clauses)[1] == 1.0


def test_light_paraphrase_still_matches_but_invention_does_not(contract_text):
    clauses = segment_clauses(contract_text)
    paraphrase = "The Provider may terminate the Agreement at any time without any notice."
    assert match_quote(paraphrase, clauses)[1] >= 0.85
    assert match_quote(FAKE_QUOTE, clauses)[1] < 0.85


def test_verify_drops_invented_and_duplicate_quotes(contract_text):
    clauses = segment_clauses(contract_text)
    kept, removed = verify_risks([risk(REAL_QUOTE), risk(FAKE_QUOTE), risk(REAL_QUOTE + " ")], clauses,
                                 {7: "termination"})
    assert removed == 1
    assert len(kept) == 1
    assert kept[0].verified and kept[0].clause_index == 7 and kept[0].category == "termination"


def test_short_quotes_are_not_trusted(contract_text):
    assert match_quote("Agreement", segment_clauses(contract_text)) == (None, 0.0)


def test_normalise():
    assert normalise("  “Hello”   World. ") == "hello\" world"


@pytest.mark.parametrize(
    ("severities", "expected"),
    [([], 0), ([Severity.HIGH], 30), ([Severity.HIGH] * 2, 51), ([Severity.HIGH] * 3, 66),
     ([Severity.LOW] * 10, 34), ([Severity.MEDIUM, Severity.LOW], 16)],
)
def test_risk_score(severities, expected):
    assert risk_score(risk("q" * 20, s) for s in severities) == expected


def test_score_is_bounded_and_monotonic():
    scores = [risk_score([risk("q" * 20)] * n) for n in range(30)]
    assert scores == sorted(scores) and scores[-1] <= 100


@pytest.mark.parametrize(("score", "band"), [(0, "Low"), (39, "Low"), (40, "Caution"), (59, "Caution"), (60, "High"), (100, "High")])
def test_bands(score, band):
    assert risk_band(score) == band
