from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from typing import Protocol

from .documents import DocumentChunk


@dataclass(frozen=True)
class VectorHit:
    chunk: DocumentChunk
    score: float


class VectorStore(Protocol):
    backend_name: str

    def index(self, chunks: list[DocumentChunk], embeddings: list[list[float]]) -> None:
        ...

    def search(
        self,
        query: str,
        query_embedding: list[float],
        top_k: int,
        candidate_pool: int = 18,
        vector_weight: float = 0.68,
        keyword_weight: float = 0.32,
        short_query_kw_boost: float = 0.18,
        use_mmr: bool = True,
        mmr_lambda: float = 0.62,
        topic_filter: str | None = None,
    ) -> list[VectorHit]:
        ...

    def source_summaries(self) -> list[dict[str, object]]:
        ...


# ---------- math helpers ----------

def cosine_similarity(a: list[float], b: list[float]) -> float:
    numerator = sum(x * y for x, y in zip(a, b))
    denom_a = math.sqrt(sum(x * x for x in a)) or 1.0
    denom_b = math.sqrt(sum(y * y for y in b)) or 1.0
    return numerator / (denom_a * denom_b)


def keyword_score(query: str, content: str) -> float:
    query_terms = set(re.findall(r"[a-zA-Z0-9_./-]+", query.lower()))
    if not query_terms:
        return 0.0
    content_terms = set(re.findall(r"[a-zA-Z0-9_./-]+", content.lower()))
    overlap = query_terms & content_terms
    return len(overlap) / len(query_terms)


def effective_weights(
    query: str,
    vector_weight: float,
    keyword_weight: float,
    short_query_kw_boost: float,
) -> tuple[float, float]:
    """Boost keyword weight for short / acronym-heavy queries."""
    word_count = len(re.findall(r"[a-zA-Z0-9_./-]+", query))
    if word_count <= 3 and short_query_kw_boost > 0:
        return (
            max(0.0, vector_weight - short_query_kw_boost),
            min(1.0, keyword_weight + short_query_kw_boost),
        )
    return vector_weight, keyword_weight


def mmr_select(
    candidates: list[tuple[DocumentChunk, list[float], float]],
    top_k: int,
    lambda_param: float,
) -> list[tuple[DocumentChunk, float]]:
    """Maximal Marginal Relevance — diversify the final set across docs / sections."""
    selected: list[tuple[DocumentChunk, list[float], float]] = []
    pool = list(candidates)
    while pool and len(selected) < top_k:
        best_idx = 0
        best_score = -float("inf")
        for idx, (chunk, vec, relevance) in enumerate(pool):
            if not selected:
                mmr = relevance
            else:
                max_sim = max(cosine_similarity(vec, sel_vec) for _, sel_vec, _ in selected)
                # extra penalty when same document_id is already in selection
                same_doc_penalty = 0.10 if any(s_chunk.document_id == chunk.document_id for s_chunk, _, _ in selected) else 0.0
                mmr = lambda_param * relevance - (1 - lambda_param) * max_sim - same_doc_penalty
            if mmr > best_score:
                best_score = mmr
                best_idx = idx
        chosen = pool.pop(best_idx)
        selected.append(chosen)
    return [(chunk, relevance) for chunk, _, relevance in selected]


# ---------- in-memory store ----------

class InMemoryVectorStore:
    def __init__(self) -> None:
        self.backend_name = "in-memory"
        self._rows: list[tuple[DocumentChunk, list[float]]] = []

    def index(self, chunks: list[DocumentChunk], embeddings: list[list[float]]) -> None:
        self._rows = list(zip(chunks, embeddings))

    def search(
        self,
        query: str,
        query_embedding: list[float],
        top_k: int,
        candidate_pool: int = 18,
        vector_weight: float = 0.68,
        keyword_weight: float = 0.32,
        short_query_kw_boost: float = 0.18,
        use_mmr: bool = True,
        mmr_lambda: float = 0.62,
        topic_filter: str | None = None,
    ) -> list[VectorHit]:
        vw, kw = effective_weights(query, vector_weight, keyword_weight, short_query_kw_boost)
        scored: list[tuple[DocumentChunk, list[float], float]] = []
        for chunk, embedding in self._rows:
            if topic_filter and chunk.topic != topic_filter:
                continue
            vec_sim = (cosine_similarity(query_embedding, embedding) + 1) / 2  # 0..1
            kw_sim = keyword_score(query, chunk.content)
            hybrid = vec_sim * vw + kw_sim * kw
            scored.append((chunk, embedding, hybrid))

        scored.sort(key=lambda triple: triple[2], reverse=True)
        candidates = scored[: max(candidate_pool, top_k)]

        if use_mmr and len(candidates) > top_k:
            chosen = mmr_select(candidates, top_k=top_k, lambda_param=mmr_lambda)
        else:
            chosen = [(chunk, score) for chunk, _, score in candidates[:top_k]]

        return [VectorHit(chunk=chunk, score=round(score, 4)) for chunk, score in chosen]

    def source_summaries(self) -> list[dict[str, object]]:
        grouped: dict[str, dict[str, object]] = {}
        for chunk, _ in self._rows:
            item = grouped.setdefault(
                chunk.document_id,
                {
                    "id": chunk.document_id,
                    "title": chunk.title,
                    "source_type": chunk.source_type,
                    "source_path": chunk.source_path,
                    "chunks": 0,
                },
            )
            item["chunks"] = int(item["chunks"]) + 1
        return sorted(grouped.values(), key=lambda item: str(item["title"]))


# ---------- postgres / pgvector store ----------

class PostgresVectorStore:
    def __init__(self, database_url: str, dimensions: int) -> None:
        import psycopg

        self.backend_name = "postgres-pgvector"
        self.database_url = database_url
        self.dimensions = dimensions
        self.psycopg = psycopg
        self._ensure_schema()

    def _connect(self):
        return self.psycopg.connect(self.database_url)

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS document_chunks (
                    id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    source_path TEXT NOT NULL,
                    section_title TEXT,
                    page_number INTEGER,
                    topic TEXT,
                    content TEXT NOT NULL,
                    embedding vector({self.dimensions}) NOT NULL,
                    metadata JSONB DEFAULT '{{}}'::jsonb,
                    search_vector tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED
                )
                """
            )
            # Add the topic column if upgrading from an older schema.
            conn.execute("ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS topic TEXT")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_document_chunks_embedding ON document_chunks USING hnsw (embedding vector_cosine_ops)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_document_chunks_search ON document_chunks USING gin (search_vector)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_document_chunks_topic ON document_chunks (topic)")

    def index(self, chunks: list[DocumentChunk], embeddings: list[list[float]]) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                for chunk, embedding in zip(chunks, embeddings):
                    cur.execute(
                        """
                        INSERT INTO document_chunks (
                            id, document_id, title, source_type, source_path, section_title,
                            page_number, topic, content, embedding, metadata
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::vector, %s::jsonb)
                        ON CONFLICT (id) DO UPDATE SET
                            content = EXCLUDED.content,
                            embedding = EXCLUDED.embedding,
                            topic = EXCLUDED.topic,
                            metadata = EXCLUDED.metadata
                        """,
                        (
                            chunk.id,
                            chunk.document_id,
                            chunk.title,
                            chunk.source_type,
                            chunk.source_path,
                            chunk.section_title,
                            chunk.page_number,
                            chunk.topic,
                            chunk.content,
                            vector_literal(embedding),
                            json.dumps(chunk.metadata),
                        ),
                    )

    def search(
        self,
        query: str,
        query_embedding: list[float],
        top_k: int,
        candidate_pool: int = 18,
        vector_weight: float = 0.68,
        keyword_weight: float = 0.32,
        short_query_kw_boost: float = 0.18,
        use_mmr: bool = True,
        mmr_lambda: float = 0.62,
        topic_filter: str | None = None,
    ) -> list[VectorHit]:
        vw, kw = effective_weights(query, vector_weight, keyword_weight, short_query_kw_boost)
        pool = max(candidate_pool, top_k)

        where_clause = "WHERE topic = %s" if topic_filter else ""
        sql_params: list[object] = [vector_literal(query_embedding), vw, query, kw]
        if topic_filter:
            sql_params.append(topic_filter)
        sql_params.append(pool)

        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    id, document_id, title, source_type, source_path, section_title,
                    page_number, topic, content, metadata, embedding,
                    ((1 - (embedding <=> %s::vector)) * %s
                        + ts_rank_cd(search_vector, plainto_tsquery('english', %s)) * %s) AS score
                FROM document_chunks
                {where_clause}
                ORDER BY score DESC
                LIMIT %s
                """,
                tuple(sql_params),
            ).fetchall()

        candidates: list[tuple[DocumentChunk, list[float], float]] = []
        for row in rows:
            chunk = DocumentChunk(
                id=row[0],
                document_id=row[1],
                title=row[2],
                source_type=row[3],
                source_path=row[4],
                section_title=row[5],
                page_number=row[6],
                topic=row[7],
                content=row[8],
                metadata=row[9] or {},
            )
            embedding = _parse_vector(row[10])
            candidates.append((chunk, embedding, float(row[11])))

        if use_mmr and len(candidates) > top_k:
            chosen = mmr_select(candidates, top_k=top_k, lambda_param=mmr_lambda)
        else:
            chosen = [(chunk, score) for chunk, _, score in candidates[:top_k]]

        return [VectorHit(chunk=chunk, score=round(score, 4)) for chunk, score in chosen]

    def source_summaries(self) -> list[dict[str, object]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT document_id, title, source_type, source_path, COUNT(*)
                FROM document_chunks
                GROUP BY document_id, title, source_type, source_path
                ORDER BY title
                """
            ).fetchall()
        return [
            {
                "id": row[0],
                "title": row[1],
                "source_type": row[2],
                "source_path": row[3],
                "chunks": row[4],
            }
            for row in rows
        ]


def vector_literal(values: list[float]) -> str:
    return "[" + ",".join(f"{value:.8f}" for value in values) + "]"


def _parse_vector(raw: object) -> list[float]:
    if isinstance(raw, (list, tuple)):
        return [float(item) for item in raw]
    if isinstance(raw, str):
        return [float(item) for item in raw.strip("[]").split(",") if item.strip()]
    return []


def build_vector_store(database_url: str | None, dimensions: int) -> VectorStore:
    if database_url:
        try:
            return PostgresVectorStore(database_url=database_url, dimensions=dimensions)
        except Exception:
            return InMemoryVectorStore()
    return InMemoryVectorStore()
