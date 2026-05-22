"""Query rewriting and expansion for domain-specific retrieval.

Two layers:
  1. Deterministic synonym expansion for acronyms and aliases (always on).
  2. Optional Groq-powered rewrite that turns a conversational question into a
     keyword-rich search query (used when GROQ_API_KEY is set).

The expanded query is fed to the embedding model only; the original question is
still shown to the user and passed to the answer LLM.
"""
from __future__ import annotations

import re
from typing import Iterable

from .settings import CopilotSettings


SYNONYMS: dict[str, tuple[str, ...]] = {
    "ch4": ("methane", "natural gas"),
    "methane": ("ch4", "natural gas"),
    "ldar": ("leak detection and repair", "leak inspection", "fugitive emissions program"),
    "co2e": ("carbon dioxide equivalent", "co2 equivalent", "global warming potential", "gwp"),
    "gwp": ("global warming potential", "co2e"),
    "ogi": ("optical gas imaging", "infrared camera", "flir"),
    "ppm": ("parts per million", "methane concentration"),
    "lel": ("lower explosive limit", "lower flammability limit"),
    "vru": ("vapor recovery unit", "flash gas capture"),
    "mrv": ("measurement reporting and verification", "monitoring reporting verification"),
    "esg": ("environmental social governance", "sustainability disclosure"),
    "tdlas": ("tunable diode laser absorption", "laser methane sensor"),
    "ooooo": ("epa rule", "subpart"),
    "oooob": ("epa new source performance standards", "epa methane rule"),
    "ooooc": ("epa emissions guidelines", "epa existing source methane rule"),
    "subpart w": ("ghg reporting program", "greenhouse gas reporting"),
    "ogmp": ("oil and gas methane partnership"),
    "imeo": ("international methane emissions observatory"),
    "super-emitter": ("large methane release", "100 kg/hr release"),
    "blowdown": ("compressor blowdown vent", "depressurization"),
    "fugitive": ("unintended leak", "equipment leak"),
    "vented": ("intentional release",),
    "flaring": ("gas flare", "combustion"),
    "comp-01": ("compressor station", "north compressor"),
    "pipe-4a": ("pipeline segment", "pipeline 4a"),
    "well-07": ("well pad 07", "wellhead 07"),
    "well-12": ("well pad 12", "wellhead 12"),
    "sep-02": ("central separator",),
    "tank-03": ("condensate tank battery",),
}


_TOKEN_RE = re.compile(r"[a-zA-Z0-9./-]+")


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def expand_synonyms(query: str) -> str:
    """Append synonym phrases for any recognized acronym / asset code in the query."""
    tokens = _tokens(query)
    seen: set[str] = set()
    additions: list[str] = []
    for raw in tokens + [query.lower()]:
        for key, expansions in SYNONYMS.items():
            if key in seen:
                continue
            if key in raw or key == raw:
                seen.add(key)
                additions.extend(expansions if isinstance(expansions, tuple) else (expansions,))
    if not additions:
        return query
    return f"{query} | related: {', '.join(unique(additions))}"


def unique(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


REWRITE_SYSTEM_PROMPT = (
    "You rewrite oil-and-gas methane monitoring questions into a single concise search query. "
    "Expand acronyms (CH4 -> methane; LDAR -> leak detection and repair; CO2e -> carbon dioxide equivalent; "
    "OGI -> optical gas imaging; OOOOb -> EPA methane rule). Include 3-6 relevant keywords. "
    "Respond with only the rewritten query, no explanation, no quotes."
)


class GroqQueryRewriter:
    def __init__(self, settings: CopilotSettings) -> None:
        self.settings = settings
        self.enabled = bool(settings.groq_api_key) and settings.use_groq_rewriter
        self.client = None
        if self.enabled:
            try:
                from openai import OpenAI

                self.client = OpenAI(api_key=settings.groq_api_key, base_url=settings.groq_base_url)
            except Exception:
                self.enabled = False

    def rewrite(self, question: str) -> str | None:
        if not self.client or not self.enabled:
            return None
        try:
            response = self.client.chat.completions.create(
                model=self.settings.groq_rewrite_model,
                messages=[
                    {"role": "system", "content": REWRITE_SYSTEM_PROMPT},
                    {"role": "user", "content": question},
                ],
                temperature=0.0,
                max_tokens=80,
            )
            text = (response.choices[0].message.content or "").strip()
            text = text.strip('"').strip("'")
            return text or None
        except Exception:
            return None


def build_search_query(question: str, rewriter: GroqQueryRewriter | None = None) -> str:
    """Compose the final string handed to the embedding model."""
    expanded = expand_synonyms(question)
    rewritten = rewriter.rewrite(question) if rewriter else None
    if rewritten and rewritten.lower() != question.lower():
        return f"{expanded} || rewrite: {rewritten}"
    return expanded
