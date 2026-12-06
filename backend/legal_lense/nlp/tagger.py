"""Tag each clause with a legal category using LegalBERT, with a keyword fallback.

Why hybrid: LegalBERT (nlpaueb/legal-bert-base-uncased) was pre-trained on
legislation, court cases and contracts, so its embeddings place "indemnify and
hold harmless" near "liability" even when the clause never uses that word. It
was not trained for sentence similarity, though, and it is a 440 MB model that
not every deployment can load. So:

1. Strong keyword evidence (e.g. "terminate", "governing law") decides the category.
2. Otherwise LegalBERT compares the clause with a short description of each
   category and picks the closest one, if it is clearly closer than the rest.
3. Without LegalBERT installed, keyword matching alone is used, and the API
   reports which method tagged each clause.

The categories decide which clauses the agents must see for long documents and
give each flagged risk a stable label.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property
from typing import Protocol

import numpy as np

from ..schemas import ClauseTag
from .clauses import Clause

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Category:
    name: str
    priority: int  # higher = more likely to hide risk; kept first when the context is cut
    keywords: tuple[str, ...]
    description: str


CATEGORIES: tuple[Category, ...] = (
    Category("liability", 10, (r"\bliab(le|ility)\b", r"\bconsequential damages\b", r"\bcap\b.*\bdamages\b"),
             "limitation of liability, damages, losses and the maximum amount a party must pay"),
    Category("indemnity", 10, (r"\bindemnif", r"\bhold harmless\b", r"\bdefend\b.*\bclaims?\b"),
             "one party must indemnify, defend and hold the other harmless against claims"),
    Category("termination", 9, (r"\bterminat", r"\bcancel(l?ation)?\b", r"\bnotice period\b"),
             "how and when the agreement can be terminated or cancelled and the notice required"),
    Category("auto_renewal", 9, (r"\bauto(matic(ally)?)?[- ]?renew", r"\brenew(s|al)?\b.*\bsuccessive\b"),
             "the agreement renews automatically for further terms unless cancelled"),
    Category("payment", 8, (r"\bpay(ment|able)?\b", r"\bfees?\b", r"\binvoice", r"\binterest\b", r"\bpenalt"),
             "fees, prices, invoices, payment deadlines, late payment interest and penalties"),
    Category("non_compete", 8, (r"\bnon[- ]?compet", r"\bnon[- ]?solicit", r"\bshall not (engage|solicit|compete)\b"),
             "restrictions on competing, working for competitors or soliciting customers or staff"),
    Category("intellectual_property", 8, (r"\bintellectual property\b", r"\bcopyright", r"\bpatent",
                                          r"\blicen[cs]e\b", r"\bwork product\b"),
             "ownership and licensing of intellectual property, inventions and work product"),
    Category("confidentiality", 7, (r"\bconfidential", r"\bnon[- ]?disclosure\b", r"\btrade secret"),
             "keeping information confidential and not disclosing it to third parties"),
    Category("data_protection", 7, (r"\bpersonal data\b", r"\bdata protection\b", r"\bprivacy\b", r"\bgdpr\b"),
             "processing and protection of personal data and privacy obligations"),
    Category("dispute_resolution", 6, (r"\bgoverning law\b", r"\bjurisdiction\b", r"\barbitrat", r"\bdispute"),
             "governing law, courts, jurisdiction, arbitration and how disputes are resolved"),
    Category("warranty", 6, (r"\bwarrant", r"\bas is\b", r"\brepresent(s|ations)\b"),
             "warranties, representations and disclaimers about quality or fitness"),
    Category("assignment", 5, (r"\bassign", r"\bsubcontract", r"\btransfer (this|the) agreement\b"),
             "transferring or assigning the agreement or its rights to another party"),
    Category("force_majeure", 4, (r"\bforce majeure\b", r"\bact of god\b",
                                  r"\bbeyond (its|their) (reasonable )?control\b"),
             "events beyond a party's control that excuse performance"),
    Category("term", 4, (r"\bterm of (this|the) agreement\b", r"\beffective date\b", r"\bcommence"),
             "the start date and duration of the agreement"),
    Category("definitions", 1, (r"\bshall mean\b", r"\bmeans\b", r"\bdefinitions?\b"),
             "definitions of words used in the agreement"),
)
OTHER = "other"
_BY_NAME = {c.name: c for c in CATEGORIES}
_COMPILED = {c.name: [re.compile(k, re.IGNORECASE) for k in c.keywords] for c in CATEGORIES}


def priority(category: str) -> int:
    return _BY_NAME[category].priority if category in _BY_NAME else 3


def keyword_scores(text: str, heading: str | None = None) -> dict[str, float]:
    """Count keyword hits; a hit in the heading counts three times."""
    scores: dict[str, float] = {}
    for name, patterns in _COMPILED.items():
        hits = sum(len(p.findall(text)) for p in patterns)
        if heading:
            hits += 3 * sum(1 for p in patterns if p.search(heading))
        if hits:
            scores[name] = float(hits)
    return scores


class Embedder(Protocol):
    name: str

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        """Return one L2-normalised vector per text."""


class LegalBertEmbedder:
    """Mean-pooled LegalBERT embeddings (CLS pooling is weaker for similarity)."""

    name = "legalbert"

    def __init__(self, model_name: str = "nlpaueb/legal-bert-base-uncased", batch_size: int = 16):
        self.model_name = model_name
        self.batch_size = batch_size

    @cached_property
    def _model(self):
        import torch
        from transformers import AutoModel, AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        model = AutoModel.from_pretrained(self.model_name)
        model.eval()
        return tokenizer, model, torch

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        tokenizer, model, torch = self._model
        vectors = []
        with torch.no_grad():
            for start in range(0, len(texts), self.batch_size):
                batch = tokenizer(
                    list(texts[start : start + self.batch_size]),
                    padding=True, truncation=True, max_length=512, return_tensors="pt",
                )
                hidden = model(**batch).last_hidden_state
                mask = batch["attention_mask"].unsqueeze(-1).float()
                pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
                vectors.append(torch.nn.functional.normalize(pooled, dim=1).numpy())
        return np.vstack(vectors) if vectors else np.zeros((0, 768))


class ClauseTagger:
    def __init__(self, embedder: Embedder | None = None, margin: float = 0.02):
        self.embedder = embedder
        self.margin = margin  # how much closer the best category must be than the runner-up

    @property
    def method(self) -> str:
        return self.embedder.name if self.embedder else "keywords"

    @cached_property
    def _category_vectors(self) -> np.ndarray:
        assert self.embedder is not None
        return self.embedder.encode([c.description for c in CATEGORIES])

    def tag(self, clauses: Sequence[Clause]) -> list[ClauseTag]:
        tags: list[ClauseTag | None] = [None] * len(clauses)
        undecided: list[int] = []
        for i, clause in enumerate(clauses):
            scores = keyword_scores(clause.text, clause.heading)
            if scores:
                best = max(scores, key=lambda n: (scores[n], priority(n)))
                tags[i] = ClauseTag(index=clause.index, heading=clause.heading, category=best,
                                    score=round(min(1.0, scores[best] / 3), 3), method="keywords")
            else:
                undecided.append(i)

        if undecided and self.embedder is not None:
            try:
                vectors = self.embedder.encode([clauses[i].text for i in undecided])
                sims = vectors @ self._category_vectors.T
                for row, i in enumerate(undecided):
                    order = np.argsort(sims[row])[::-1]
                    best, second = sims[row][order[0]], sims[row][order[1]]
                    category = CATEGORIES[order[0]].name if best - second >= self.margin else OTHER
                    tags[i] = ClauseTag(index=clauses[i].index, heading=clauses[i].heading,
                                        category=category, score=round(float(best), 3), method=self.embedder.name)
            except Exception:  # model download or memory failure: degrade, don't fail the request
                log.exception("LegalBERT tagging failed; falling back to keywords")

        return [t or ClauseTag(index=c.index, heading=c.heading, category=OTHER, score=0.0, method="keywords")
                for t, c in zip(tags, clauses, strict=True)]


def build_tagger(use_legalbert: bool, model_name: str) -> ClauseTagger:
    if not use_legalbert:
        return ClauseTagger()
    import importlib.util

    if importlib.util.find_spec("transformers") is None or importlib.util.find_spec("torch") is None:
        log.warning("USE_LEGALBERT is on but transformers/torch are not installed; using keyword tagging")
        return ClauseTagger()
    return ClauseTagger(LegalBertEmbedder(model_name))
