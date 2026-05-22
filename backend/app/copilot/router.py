from __future__ import annotations

import re

from .schemas import CopilotRoute


LIVE_TERMS = {
    "alert", "alerts", "dashboard", "sensor", "sensors", "ppm",
    "current", "today", "now", "live", "real-time", "realtime",
    "report", "emissions", "leak", "leaks",
    "comp-01", "pipe-4a", "well-07", "well-12", "sep-02", "tank-03",
    "kpi", "cost", "value", "risk", "shift",
}

DOMAIN_TERMS = {
    "what", "why", "explain", "define", "definition", "how does",
    "methane", "ch4", "ldar", "ogi", "co2e", "gwp", "flaring",
    "regulation", "epa", "ooooo", "oooob", "ooooc", "subpart",
    "eu", "regulation", "compliance", "rule",
    "esg", "intensity", "ogmp", "imeo",
    "upstream", "midstream", "downstream",
    "architecture", "rag", "pipeline",
}

TOPIC_HINTS: dict[str, tuple[str, ...]] = {
    "regulation": ("epa", "regulation", "rule", "subpart", "compliance", "oooob", "ooooc", "directive", "2024/1787"),
    "ldar": ("ldar", "ogi", "drone", "satellite", "survey", "method 21", "leak detection"),
    "reporting": ("co2e", "gwp", "esg", "report", "csv", "audit", "intensity"),
    "sensor-physics": ("ppm", "wind", "plume", "calibration", "drift", "battery", "dispersion"),
    "scenario": ("scenario", "simulate", "inject", "what if", "kg/hr"),
}


def route_question(question: str) -> CopilotRoute:
    text = question.lower()
    if re.search(r"\b(simulate|scenario|what if|inject)\b", text):
        return "scenario"
    has_live = any(term in text for term in LIVE_TERMS)
    has_domain = any(term in text for term in DOMAIN_TERMS)
    if has_live and has_domain:
        return "hybrid"
    if has_live:
        return "live_dashboard"
    return "domain_rag"


def detect_topic_hint(question: str) -> str | None:
    """Return a topic to filter by, only if confidence is high (>= 2 keyword hits)."""
    text = question.lower()
    scores: dict[str, int] = {}
    for topic, keywords in TOPIC_HINTS.items():
        scores[topic] = sum(text.count(keyword) for keyword in keywords)
    best = max(scores, key=lambda key: scores[key])
    return best if scores[best] >= 2 else None
