from __future__ import annotations

import re

from .schemas import Citation, Groundedness
from .settings import CopilotSettings


SYSTEM_PROMPT = """You are MethaneGuard Copilot, an emissions intelligence assistant for oil and gas methane monitoring.

Style:
- Operator-focused. Concise, concrete, grounded in the provided context.
- Prefer numbers from the context over generic descriptions.
- When the user asks for action, end with one clear next step.
- When live dashboard data is present, prioritize it for current-state questions.
- When knowledge snippets are present, use them for definitions, domain background, and rationale.

Rules:
- Do not invent sensor readings, regulations, costs, or thresholds that are not in the context.
- If the context does not cover something, say so plainly and suggest where the user could look (a citation title, a dashboard panel).
- When citing a numeric value, quote the source by title/section so the operator can verify."""


GROUNDEDNESS_SYSTEM_PROMPT = (
    "You are an evaluator. Read the SOURCES and the ANSWER. "
    "Decide whether every factual claim in the ANSWER is supported by the SOURCES. "
    "Respond on the FIRST LINE with one of: GROUNDED, PARTIAL, UNGROUNDED. "
    "On the SECOND LINE: a confidence score between 0 and 1. "
    "On the THIRD LINE: a one-sentence note (max 25 words)."
)


def build_prompt(question: str, context: str, citations: list[Citation]) -> str:
    source_lines = []
    for index, citation in enumerate(citations, start=1):
        section = f" / {citation.section_title}" if citation.section_title else ""
        page = f" p.{citation.page_number}" if citation.page_number else ""
        source_lines.append(f"[{index}] {citation.title}{section}{page} ({citation.source_path})")
    return "\n\n".join(
        [
            "Context:",
            context or "No retrieved context was available.",
            "Sources:",
            "\n".join(source_lines) or "No sources.",
            "User question:",
            question,
        ]
    )


class AnswerGenerator:
    def __init__(self, settings: CopilotSettings) -> None:
        self.settings = settings
        self.model = settings.chat_model
        self.offline_mode = settings.offline_mode or not settings.groq_api_key
        self.client = None
        if not self.offline_mode:
            try:
                from openai import OpenAI

                self.client = OpenAI(
                    api_key=settings.groq_api_key,
                    base_url=settings.groq_base_url,
                )
            except Exception:
                self.offline_mode = True

    def answer(self, question: str, context: str, citations: list[Citation]) -> str:
        if self.client and not self.offline_mode:
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": build_prompt(question, context, citations)},
                    ],
                    temperature=0.2,
                )
                output_text = response.choices[0].message.content
                if output_text:
                    return output_text.strip()
            except Exception:
                pass
        return fallback_answer(question, context, citations)

    def assess_groundedness(self, answer: str, citations: list[Citation]) -> Groundedness | None:
        if not (self.client and not self.offline_mode and self.settings.use_groundedness_check):
            return None
        if not citations:
            return None
        sources_block = "\n\n".join(
            f"[{idx + 1}] {citation.title} (snippet): {citation.snippet}"
            for idx, citation in enumerate(citations[:6])
        )
        user_msg = f"SOURCES:\n{sources_block}\n\nANSWER:\n{answer}"
        try:
            response = self.client.chat.completions.create(
                model=self.settings.groq_rewrite_model,
                messages=[
                    {"role": "system", "content": GROUNDEDNESS_SYSTEM_PROMPT},
                    {"role": "user", "content": user_msg},
                ],
                temperature=0.0,
                max_tokens=120,
            )
            text = (response.choices[0].message.content or "").strip()
        except Exception:
            return None
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if not lines:
            return None
        verdict = lines[0].upper()
        try:
            confidence = float(lines[1]) if len(lines) > 1 else 0.5
        except ValueError:
            confidence = 0.5
        notes = lines[2] if len(lines) > 2 else None
        return Groundedness(
            grounded=verdict.startswith("GROUNDED"),
            confidence=max(0.0, min(1.0, confidence)),
            notes=notes,
        )


def fallback_answer(question: str, context: str, citations: list[Citation]) -> str:
    """Used when Groq is unavailable. Pulls real text from the top chunk rather than canned strings."""
    lowered = question.lower()
    live_lines = [line for line in context.splitlines() if line.startswith("- ")][:6]
    primary = citations[0] if citations else None
    snippet = _shorten(primary.snippet, 320) if primary else ""

    source_note = ""
    if citations:
        names: list[str] = []
        for citation in citations:
            label = citation.title
            if citation.section_title:
                label = f"{citation.title} / {citation.section_title}"
            if label not in names:
                names.append(label)
        source_note = " Sources: " + "; ".join(names[:3]) + "."

    if any(term in lowered for term in ["alert", "comp-01", "pipe-4a", "well-07", "well-12", "sensor", "dashboard", "current"]):
        lead = "Looking at the live dashboard right now: " + " ".join(live_lines[:4])
        if snippet:
            lead += f" Domain context — {snippet}"
        return lead + " Next step: verify the highest-reading sensors and dispatch LDAR to the probable asset." + source_note

    if any(term in lowered for term in ["co2e", "gwp", "report", "esg", "emissions report"]):
        lead = "MethaneGuard reports emissions on a 20-year CO2e basis (GWP ~82.5)."
        if snippet:
            lead += f" From the knowledge base: {snippet}"
        lead += " The same numbers feed the operations dashboard and the daily/weekly compliance CSV export."
        return lead + source_note

    if any(term in lowered for term in ["ldar", "ogi", "satellite", "drone", "method 21"]):
        if snippet:
            return f"On LDAR — {snippet}" + source_note
        return (
            "LDAR (Leak Detection and Repair) combines continuous fixed sensors, periodic OGI camera surveys, "
            "aerial / drone flights, and satellite super-emitter monitoring. MethaneGuard fuses these layers into a single alert workflow."
            + source_note
        )

    if snippet:
        return snippet + source_note
    return (
        "MethaneGuard Copilot combines live telemetry with an oil-and-gas knowledge base — methane, LDAR, "
        "emissions reporting, and operator response. Ask a more specific question to get a grounded answer." + source_note
    )


def _shorten(text: str, max_chars: int) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[: max_chars - 1].rsplit(" ", 1)[0] + "…"
