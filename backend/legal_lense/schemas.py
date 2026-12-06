"""Data models shared by the pipeline, the agents and the API."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class Severity(StrEnum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class RiskType(StrEnum):
    FINANCIAL = "Financial"
    LIABILITY = "Liability"
    TERMINATION = "Termination"
    CONFIDENTIALITY = "Confidentiality"
    IP = "Intellectual Property"
    COMPLIANCE = "Compliance"
    DISPUTE = "Dispute Resolution"
    OPERATIONAL = "Operational"
    OTHER = "Other"


# --- What each agent returns (used as CrewAI output_pydantic) ----------------


class SummaryOutput(BaseModel):
    document_type: str = Field(description="e.g. Non-Disclosure Agreement, Lease, Employment Contract")
    parties: list[str] = Field(default_factory=list, description="Named parties and their roles")
    key_points: list[str] = Field(
        description="3-7 short bullets: purpose, obligations, term, payment, termination, liability"
    )


class LegalTerm(BaseModel):
    term: str
    meaning: str = Field(description="Plain-language meaning, 1-2 sentences")
    why_it_matters: str = Field(description="What this term means for the reader of this specific document")


class TermsOutput(BaseModel):
    terms: list[LegalTerm] = Field(default_factory=list)


class RiskClause(BaseModel):
    quote: str = Field(description="Exact sentence copied word for word from the document")
    risk_type: RiskType
    severity: Severity
    explanation: str = Field(description="Why this is risky for the reader, <= 30 words")
    suggestion: str = Field(description="What to ask for or check before signing, <= 30 words")
    # Filled in by the pipeline after the LLM, never by the model:
    verified: bool = False
    clause_index: int | None = None
    category: str | None = None


class InterpretationOutput(BaseModel):
    plain_english: str = Field(description="2-3 short paragraphs explaining what the document means for the reader")
    risks: list[RiskClause] = Field(default_factory=list)


class ComposedReport(BaseModel):
    """Final output of the response-composition agent."""

    title: str
    bottom_line: str = Field(description="One or two sentences: the single most important thing to know")
    summary: SummaryOutput
    terms: list[LegalTerm] = Field(default_factory=list)
    plain_english: str
    risks: list[RiskClause] = Field(default_factory=list)
    questions_to_ask: list[str] = Field(default_factory=list, description="Up to 5 questions to raise before signing")


# --- What the pipeline returns -------------------------------------------------


class PageInfo(BaseModel):
    number: int
    source: str  # "text-layer" | "ocr" | "docx" | "txt" | "image"
    engine: str | None = None
    confidence: float | None = None
    chars: int


class ClauseTag(BaseModel):
    index: int
    heading: str | None
    category: str
    score: float
    method: str  # "legalbert" | "keywords"


class Diagnostics(BaseModel):
    pages: list[PageInfo]
    ocr_pages: int
    clause_count: int
    clause_tags: list[ClauseTag]
    context_truncated: bool
    tagger: str
    model: str
    timings_ms: dict[str, int]
    usage: dict[str, int | bool] = Field(default_factory=dict)
    unverified_quotes_removed: int


class AnalysisResult(BaseModel):
    id: str
    filename: str
    sha256: str
    created_at: str
    cached: bool = False
    risk_score: int
    risk_band: str
    report: ComposedReport
    diagnostics: Diagnostics
    disclaimer: str = (
        "Legal Lense is an AI assistant, not a lawyer. It can miss or misread clauses. "
        "Check important points against the original document and get legal advice before acting."
    )


class DocumentSummary(BaseModel):
    id: str
    filename: str
    created_at: str
    risk_score: int
    risk_band: str
    title: str
