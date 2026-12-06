import numpy as np

from legal_lense.nlp import CATEGORIES, ClauseTagger, build_context, segment_clauses
from legal_lense.nlp.tagger import OTHER, build_tagger, keyword_scores


def test_segments_numbered_sections(contract_text):
    clauses = segment_clauses(contract_text)
    headings = [c.heading for c in clauses]
    assert "5. Limitation of Liability" in headings
    assert "8. Governing Law" in headings
    assert len(clauses) == 9  # title + 8 sections


def test_paragraph_fallback_when_no_headings():
    text = "First paragraph about payment.\n\nSecond paragraph about termination."
    clauses = segment_clauses(text)
    assert [c.heading for c in clauses] == [None, None]
    assert len(clauses) == 2


def test_long_clause_is_split_at_sentences():
    long = "1. Fees\n" + " ".join(f"Sentence number {i} about fees and payment." for i in range(200)) + "\n2. End\nDone."
    clauses = segment_clauses(long)
    assert all(len(c.text) <= 1600 for c in clauses)
    assert sum(1 for c in clauses if c.heading == "1. Fees") > 1


def test_keyword_tagging(contract_text):
    tags = {t.heading: t.category for t in ClauseTagger().tag(segment_clauses(contract_text))}
    assert tags["4. Automatic Renewal"] == "auto_renewal"
    assert tags["5. Limitation of Liability"] == "liability"
    assert tags["6. Indemnity"] == "indemnity"
    assert tags["7. Termination"] == "termination"
    assert tags["8. Governing Law"] == "dispute_resolution"


def test_heading_counts_more_than_body():
    scores = keyword_scores("The fee is payable on termination.", heading="Termination")
    assert max(scores, key=scores.get) == "termination"


class FakeEmbedder:
    """Maps text to a one-hot vector for whichever category description shares the most words."""

    name = "legalbert"

    def encode(self, texts):
        out = np.zeros((len(texts), len(CATEGORIES)))
        for i, text in enumerate(texts):
            words = set(text.lower().split())
            overlaps = [len(words & set(c.description.split())) for c in CATEGORIES]
            out[i, int(np.argmax(overlaps))] = 1.0
        return out


def test_embedding_path_used_when_no_keywords():
    from legal_lense.nlp.clauses import Clause

    clause = Clause(0, None, "events beyond a party's control that excuse performance such as storms")
    tag = ClauseTagger(FakeEmbedder()).tag([clause])[0]
    assert tag.method == "legalbert"
    assert tag.category == "force_majeure"


def test_embedding_failure_degrades_to_other():
    from legal_lense.nlp.clauses import Clause

    class Broken:
        name = "legalbert"

        def encode(self, texts):
            raise MemoryError

    tag = ClauseTagger(Broken()).tag([Clause(0, None, "Nothing recognisable here at all.")])[0]
    assert tag.category == OTHER


def test_build_tagger_without_torch_uses_keywords():
    assert build_tagger(False, "x").method == "keywords"


def test_context_fits_budget(contract_text):
    clauses = segment_clauses(contract_text)
    tags = ClauseTagger().tag(clauses)
    full, truncated = build_context(clauses, tags, 100_000)
    assert not truncated and "[C5]" in full

    small, truncated = build_context(clauses, tags, 600)
    assert truncated
    assert "Limitation of Liability" in small or "indemnify" in small  # high-priority clauses survive
    assert "Effective Date" not in small  # low-priority term clause is dropped first
