"""Run the four-agent CrewAI workflow on Gemini.

    summarizer ─┐
    terminology ├─(run in parallel)─► composer ─► ComposedReport
    interpreter ┘

The first three agents only need the document, not each other's output, so they
run as async tasks at the same time; the composer waits for all three. Every task
returns a Pydantic model, so the output is validated structure rather than prose
that has to be parsed. If the composer still fails, the three validated outputs
are merged deterministically instead of failing the request.
"""

from __future__ import annotations

import logging
from typing import Any, Protocol

from ..config import Settings
from ..schemas import ComposedReport, InterpretationOutput, SummaryOutput, TermsOutput
from . import prompts

log = logging.getLogger(__name__)


class LLMUnavailableError(RuntimeError):
    """The LLM is not configured or the call failed."""


class AnalysisRunner(Protocol):
    model_name: str

    def run(self, document: str) -> tuple[ComposedReport, dict[str, Any]]:
        """Return the composed report and usage metadata (e.g. token counts)."""


def merge_outputs(summary: SummaryOutput, terms: TermsOutput, interp: InterpretationOutput) -> ComposedReport:
    """Deterministic stand-in for the composer agent."""
    high = [r for r in interp.risks if r.severity.value == "High"]
    if high:
        bottom = f"{len(high)} high-severity clause(s) need attention, starting with: {high[0].explanation}"
    elif interp.risks:
        bottom = f"{len(interp.risks)} clause(s) are worth checking before you sign."
    else:
        bottom = "No clearly unfavourable clauses were found, but read the key points before you sign."
    return ComposedReport(
        title=summary.document_type,
        bottom_line=bottom,
        summary=summary,
        terms=terms.terms,
        plain_english=interp.plain_english,
        risks=interp.risks,
        questions_to_ask=[r.suggestion for r in interp.risks[:5]],
    )


class CrewRunner:
    def __init__(self, settings: Settings):
        if not settings.gemini_api_key:
            raise LLMUnavailableError("GEMINI_API_KEY is not set. Add it to backend/.env.")
        self.settings = settings
        self.model_name = settings.gemini_model

    def _llm(self):
        from crewai import LLM

        return LLM(
            model=f"gemini/{self.settings.gemini_model}",
            api_key=self.settings.gemini_api_key,
            temperature=self.settings.temperature,
        )

    def _crew(self):
        from crewai import Agent, Crew, Process, Task

        llm = self._llm()

        def agent(spec: prompts.AgentSpec) -> Agent:
            return Agent(role=spec.role, goal=spec.goal, backstory=spec.backstory, llm=llm,
                         allow_delegation=False, verbose=False, max_iter=3)

        summarizer, terminology = agent(prompts.SUMMARIZER), agent(prompts.TERMINOLOGY)
        interpreter, composer = agent(prompts.INTERPRETER), agent(prompts.COMPOSER)

        summary_task = Task(description=prompts.SUMMARY_TASK, expected_output=prompts.SUMMARY_EXPECTED,
                            agent=summarizer, output_pydantic=SummaryOutput, async_execution=True)
        terms_task = Task(description=prompts.TERMS_TASK, expected_output=prompts.TERMS_EXPECTED,
                          agent=terminology, output_pydantic=TermsOutput, async_execution=True)
        interpret_task = Task(description=prompts.INTERPRET_TASK, expected_output=prompts.INTERPRET_EXPECTED,
                              agent=interpreter, output_pydantic=InterpretationOutput, async_execution=True)
        compose_task = Task(description=prompts.COMPOSE_TASK, expected_output=prompts.COMPOSE_EXPECTED,
                            agent=composer, output_pydantic=ComposedReport,
                            context=[summary_task, terms_task, interpret_task])

        crew = Crew(agents=[summarizer, terminology, interpreter, composer],
                    tasks=[summary_task, terms_task, interpret_task, compose_task],
                    process=Process.sequential, verbose=False)
        return crew, (summary_task, terms_task, interpret_task)

    def run(self, document: str) -> tuple[ComposedReport, dict[str, Any]]:
        crew, (summary_task, terms_task, interpret_task) = self._crew()
        try:
            result = crew.kickoff(inputs={"document": document})
        except Exception as exc:
            raise LLMUnavailableError(f"The language model call failed: {exc}") from exc

        usage = _usage(result)
        report = getattr(result, "pydantic", None)
        if isinstance(report, ComposedReport):
            return report, usage

        log.warning("Composer did not return a valid report; merging agent outputs directly")
        parts = [getattr(t.output, "pydantic", None) for t in (summary_task, terms_task, interpret_task)]
        if not (isinstance(parts[0], SummaryOutput) and isinstance(parts[2], InterpretationOutput)):
            raise LLMUnavailableError("The agents did not return valid structured output.")
        terms = parts[1] if isinstance(parts[1], TermsOutput) else TermsOutput()
        usage["composer_fallback"] = True
        return merge_outputs(parts[0], terms, parts[2]), usage


def _usage(result: Any) -> dict[str, Any]:
    metrics = getattr(result, "token_usage", None)
    if metrics is None:
        return {}
    fields = ("total_tokens", "prompt_tokens", "completion_tokens", "successful_requests")
    return {f: getattr(metrics, f) for f in fields if getattr(metrics, f, None) is not None}
