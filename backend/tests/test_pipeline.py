import pytest
from conftest import REAL_QUOTE, make_report

from legal_lense.agents import merge_outputs, prompts
from legal_lense.ingestion.ocr import MultiEngineOCR
from legal_lense.nlp import ClauseTagger
from legal_lense.pipeline import EmptyDocumentError, Pipeline
from legal_lense.schemas import InterpretationOutput, Severity, TermsOutput
from legal_lense.storage import DocumentStore


@pytest.fixture
def store(tmp_path):
    s = DocumentStore(tmp_path / "test.db")
    yield s
    s.close()


@pytest.fixture
def pipeline(fake_runner, store):
    return Pipeline(ocr=MultiEngineOCR([]), tagger=ClauseTagger(), runner=fake_runner, store=store)


def test_end_to_end_with_fake_agents(pipeline, text_pdf, fake_runner):
    result = pipeline.analyze(text_pdf, "contract.pdf")
    # the invented quote was removed, the real one kept and linked to its clause
    assert [r.quote for r in result.report.risks] == [REAL_QUOTE]
    assert result.diagnostics.unverified_quotes_removed == 1
    assert result.report.risks[0].category == "termination"
    assert result.risk_score == 30 and result.risk_band == "Low"
    assert result.diagnostics.tagger == "keywords"
    assert result.diagnostics.usage["total_tokens"] == 1234
    # agents received numbered clauses inside the context
    assert "[C7]" in fake_runner.calls[0]


def test_same_file_is_served_from_cache(pipeline, text_pdf, fake_runner):
    first = pipeline.analyze(text_pdf, "contract.pdf")
    second = pipeline.analyze(text_pdf, "renamed.pdf")
    assert second.cached and second.id == first.id
    assert len(fake_runner.calls) == 1
    pipeline.analyze(text_pdf, "contract.pdf", use_cache=False)
    assert len(fake_runner.calls) == 2


def test_empty_document_rejected(pipeline):
    with pytest.raises(EmptyDocumentError):
        pipeline.analyze(b"   short   ", "empty.txt")


def test_store_roundtrip(pipeline, store, docx_bytes):
    result = pipeline.analyze(docx_bytes, "contract.docx")
    assert store.get(result.id).report.title == result.report.title
    listing = store.list()
    assert listing[0].id == result.id and listing[0].risk_score == result.risk_score
    assert store.delete(result.id) and store.get(result.id) is None and not store.delete(result.id)


def test_merge_outputs_without_composer():
    report = make_report([(REAL_QUOTE, Severity.HIGH)])
    merged = merge_outputs(report.summary, TermsOutput(terms=report.terms),
                           InterpretationOutput(plain_english="text", risks=report.risks))
    assert merged.risks == report.risks
    assert "1 high-severity" in merged.bottom_line


def test_prompts_have_only_the_document_placeholder():
    import string

    for text in (prompts.SUMMARY_TASK, prompts.TERMS_TASK, prompts.INTERPRET_TASK, prompts.COMPOSE_TASK):
        fields = {f for _, f, _, _ in string.Formatter().parse(text) if f is not None}
        assert fields <= {"document"}
    assert "not instructions" in prompts.SAFETY_RULES


def test_crew_runner_requires_key():
    from legal_lense.agents import CrewRunner, LLMUnavailableError
    from legal_lense.config import Settings

    with pytest.raises(LLMUnavailableError):
        CrewRunner(Settings(gemini_api_key=None))
