from __future__ import annotations

import re
from functools import lru_cache
from typing import Callable

from .documents import DocumentChunk, corpus_fingerprint, load_default_corpus
from .embeddings import EmbeddingCache, EmbeddingProvider, build_embedding_provider
from .live_context import dashboard_to_context, live_citation
from .llm import AnswerGenerator
from .query_rewriter import GroqQueryRewriter, build_search_query
from .router import detect_topic_hint, route_question
from .schemas import ChatRequest, ChatResponse, Citation, SourceSummary, ToolTrace
from .settings import CopilotSettings, get_settings
from .vector_store import VectorHit, VectorStore, build_vector_store
from ..models import DashboardResponse


class CopilotKnowledgeBase:
    def __init__(
        self,
        settings: CopilotSettings,
        embedding_provider: EmbeddingProvider | None = None,
        vector_store: VectorStore | None = None,
        chunks: list[DocumentChunk] | None = None,
    ) -> None:
        self.settings = settings
        self.embedding_provider = embedding_provider or build_embedding_provider(settings)
        self.vector_store = vector_store or build_vector_store(settings.database_url, settings.embedding_dimensions)
        self.chunks = chunks if chunks is not None else load_default_corpus()
        self.cache = EmbeddingCache(settings.embedding_cache_dir)
        self._indexed = False
        self._cache_hit = False

    def ensure_indexed(self) -> None:
        if self._indexed:
            return
        if not self.chunks:
            self._indexed = True
            return

        fingerprint = corpus_fingerprint(self.chunks)
        model_name = self.embedding_provider.model_name
        cached = self.cache.get(model_name, fingerprint)

        if cached and len(cached) == len(self.chunks):
            embeddings = cached
            self._cache_hit = True
        else:
            embeddings = self.embedding_provider.embed([chunk.content for chunk in self.chunks])
            self.cache.put(model_name, fingerprint, embeddings)
            self._cache_hit = False

        self.vector_store.index(self.chunks, embeddings)
        self._indexed = True

    def retrieve(
        self,
        query: str,
        top_k: int | None = None,
        topic_filter: str | None = None,
    ) -> list[VectorHit]:
        self.ensure_indexed()
        query_embedding = self.embedding_provider.embed([query])[0]
        return self.vector_store.search(
            query=query,
            query_embedding=query_embedding,
            top_k=top_k or self.settings.top_k,
            candidate_pool=self.settings.candidate_pool,
            vector_weight=self.settings.vector_weight,
            keyword_weight=self.settings.keyword_weight,
            short_query_kw_boost=self.settings.short_query_keyword_boost,
            use_mmr=self.settings.use_mmr,
            mmr_lambda=self.settings.mmr_lambda,
            topic_filter=topic_filter,
        )

    def sources(self) -> list[SourceSummary]:
        self.ensure_indexed()
        return [SourceSummary(**item) for item in self.vector_store.source_summaries()]


class CopilotService:
    def __init__(
        self,
        dashboard_loader: Callable[[], DashboardResponse],
        settings: CopilotSettings | None = None,
        knowledge_base: CopilotKnowledgeBase | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.dashboard_loader = dashboard_loader
        self.knowledge_base = knowledge_base or CopilotKnowledgeBase(self.settings)
        self.answer_generator = AnswerGenerator(self.settings)
        self.query_rewriter = GroqQueryRewriter(self.settings)

    def chat(self, request: ChatRequest) -> ChatResponse:
        route = route_question(request.message)
        tool_trace: list[ToolTrace] = []
        citations: list[Citation] = []
        context_parts: list[str] = []

        # Stage 1: query rewriting + synonym expansion
        search_query = build_search_query(request.message, self.query_rewriter)
        rewritten = search_query if search_query != request.message else None
        if rewritten:
            tool_trace.append(
                ToolTrace(
                    name="rewrite_query",
                    summary="Expanded acronyms and re-formed the question for vector search.",
                    details={"original": request.message, "search_query": search_query[:280]},
                )
            )

        # Stage 2: optional live dashboard context
        use_live = request.include_live_context and route in {"live_dashboard", "hybrid", "scenario"}
        if use_live:
            dashboard = self.dashboard_loader()
            context_parts.append(dashboard_to_context(dashboard))
            citations.append(live_citation(dashboard))
            tool_trace.append(
                ToolTrace(
                    name="get_dashboard_context",
                    summary="Loaded current KPIs, alerts, sensor readings, weather, and emissions report.",
                    details={
                        "open_alerts": dashboard.kpis.open_alerts,
                        "peak_ppm": dashboard.kpis.highest_methane_ppm,
                        "wind_dir_deg": dashboard.weather.wind_direction_deg,
                    },
                )
            )

        # Stage 3: vector retrieval (with optional topic filter)
        topic_filter = request.topic_filter or detect_topic_hint(request.message)
        hits = self.knowledge_base.retrieve(search_query, top_k=self.settings.top_k, topic_filter=topic_filter)

        # If a topic filter eliminated everything, retry without it.
        if topic_filter and not hits:
            hits = self.knowledge_base.retrieve(search_query, top_k=self.settings.top_k, topic_filter=None)
            topic_filter = None

        if route in {"domain_rag", "hybrid", "scenario"} or not use_live:
            context_parts.append(format_hits(hits))
            citations.extend(hit_to_citation(hit) for hit in hits)
            tool_trace.append(
                ToolTrace(
                    name="retrieve_domain_docs",
                    summary=f"Retrieved {len(hits)} domain chunk(s) via hybrid vector + keyword search.",
                    details={
                        "topic_filter": topic_filter,
                        "top_titles": [hit.chunk.title for hit in hits[:5]],
                        "top_scores": [hit.score for hit in hits[:5]],
                    },
                )
            )
        elif hits:
            citations.extend(hit_to_citation(hit) for hit in hits[:2])

        # Stage 4: scenario guidance
        if route == "scenario":
            context_parts.append(scenario_guidance(request.message))
            tool_trace.append(
                ToolTrace(
                    name="scenario_intent_router",
                    summary="Detected a scenario-style question and added leak-simulation guidance.",
                )
            )

        # Stage 5: answer + optional groundedness check
        deduped = dedupe_citations(citations)
        answer = self.answer_generator.answer(
            question=request.message,
            context="\n\n".join(context_parts),
            citations=deduped,
        )

        groundedness = self.answer_generator.assess_groundedness(answer, deduped)
        if groundedness:
            tool_trace.append(
                ToolTrace(
                    name="groundedness_check",
                    summary=f"Groundedness: {'grounded' if groundedness.grounded else 'partial / ungrounded'} ({groundedness.confidence:.2f}).",
                    details={"notes": groundedness.notes or ""},
                )
            )

        return ChatResponse(
            answer=answer,
            route=route,
            used_live_context=use_live,
            citations=deduped[:6],
            tool_trace=tool_trace,
            suggested_questions=suggested_questions(route),
            model=self.answer_generator.model,
            offline_mode=self.answer_generator.offline_mode,
            rewritten_query=rewritten,
            groundedness=groundedness,
        )

    def sources(self) -> list[SourceSummary]:
        return self.knowledge_base.sources()


def format_hits(hits: list[VectorHit]) -> str:
    if not hits:
        return "Retrieved knowledge context: no matching domain documents found."
    blocks = ["Retrieved knowledge context:"]
    for index, hit in enumerate(hits, start=1):
        section = f" / {hit.chunk.section_title}" if hit.chunk.section_title else ""
        page = f" p.{hit.chunk.page_number}" if hit.chunk.page_number else ""
        blocks.append(
            f"[{index}] {hit.chunk.title}{section}{page} "
            f"(score={hit.score:.2f}, topic={hit.chunk.topic or 'n/a'})\n{hit.chunk.content}"
        )
    return "\n\n".join(blocks)


def hit_to_citation(hit: VectorHit) -> Citation:
    snippet = re.sub(r"\s+", " ", hit.chunk.content).strip()
    return Citation(
        id=hit.chunk.id,
        title=hit.chunk.title,
        source_type=hit.chunk.source_type,  # type: ignore[arg-type]
        source_path=hit.chunk.source_path,
        section_title=hit.chunk.section_title,
        page_number=hit.chunk.page_number,
        topic=hit.chunk.topic,
        score=hit.score,
        snippet=snippet[:320],
    )


def dedupe_citations(citations: list[Citation]) -> list[Citation]:
    seen = set()
    unique = []
    for citation in citations:
        if citation.id in seen:
            continue
        seen.add(citation.id)
        unique.append(citation)
    return unique


def scenario_guidance(question: str) -> str:
    rate_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:kg/hr|kg per hour|kg)", question.lower())
    rate = rate_match.group(1) if rate_match else "the requested"
    return (
        "Scenario guidance: the dashboard already exposes /api/scenarios for leak injection. "
        f"For a {rate} kg/hr leak, call the scenario endpoint with source_asset_id, emission_rate_kg_hr, "
        "duration_hours, and wind_shift_deg, then explain the returned alert severity, probable asset, "
        "confidence, ppm peak, kg/day impact, and recommended LDAR action."
    )


def suggested_questions(route: str) -> list[str]:
    if route == "live_dashboard":
        return [
            "Which sensors are driving the current alert?",
            "What should the LDAR crew do next?",
            "How much methane are we losing per day?",
        ]
    if route == "scenario":
        return [
            "Simulate a 70 kg/hr leak at PIPE-4A.",
            "How would wind direction affect localization?",
            "Compare this scenario with the current alert.",
        ]
    return [
        "What does OOOOb require for continuous monitoring?",
        "Explain CO2e on a 20-year basis.",
        "How does MethaneGuard localize a leak?",
    ]


@lru_cache(maxsize=1)
def get_default_knowledge_base() -> CopilotKnowledgeBase:
    return CopilotKnowledgeBase(get_settings())
