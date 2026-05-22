from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


ChatRole = Literal["user", "assistant"]
CopilotRoute = Literal["live_dashboard", "domain_rag", "hybrid", "scenario"]


class ChatMessage(BaseModel):
    role: ChatRole
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=2500)
    session_id: str | None = None
    history: list[ChatMessage] = Field(default_factory=list)
    include_live_context: bool = True
    topic_filter: str | None = None


class Citation(BaseModel):
    id: str
    title: str
    source_type: Literal["markdown", "pdf", "live"]
    source_path: str
    section_title: str | None = None
    page_number: int | None = None
    topic: str | None = None
    score: float = 0
    snippet: str


class ToolTrace(BaseModel):
    name: str
    summary: str
    details: dict[str, object] = Field(default_factory=dict)


class Groundedness(BaseModel):
    grounded: bool
    confidence: float = Field(ge=0, le=1)
    notes: str | None = None


class ChatResponse(BaseModel):
    answer: str
    route: CopilotRoute
    used_live_context: bool
    citations: list[Citation]
    tool_trace: list[ToolTrace]
    suggested_questions: list[str]
    model: str
    offline_mode: bool
    rewritten_query: str | None = None
    groundedness: Groundedness | None = None


class SourceSummary(BaseModel):
    id: str
    title: str
    source_type: str
    source_path: str
    chunks: int
