from __future__ import annotations

import os
from dataclasses import dataclass


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, ""))
    except (TypeError, ValueError):
        return default


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, ""))
    except (TypeError, ValueError):
        return default


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class CopilotSettings:
    # Groq (chat + optional query rewriter)
    chat_model: str = os.getenv("GROQ_CHAT_MODEL", "llama-3.3-70b-versatile")
    groq_rewrite_model: str = os.getenv("GROQ_REWRITE_MODEL", "llama-3.1-8b-instant")
    groq_api_key: str | None = os.getenv("GROQ_API_KEY")
    groq_base_url: str = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
    use_groq_rewriter: bool = _env_bool("USE_GROQ_REWRITER", True)
    use_groundedness_check: bool = _env_bool("USE_GROUNDEDNESS_CHECK", False)

    # Embeddings (local sentence-transformers)
    embedding_model: str = os.getenv("ST_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    embedding_dimensions: int = _env_int("EMBEDDING_DIMENSIONS", 384)
    embedding_cache_dir: str = os.getenv("EMBEDDING_CACHE_DIR", ".cache/methaneguard-embeddings")

    # Retrieval
    top_k: int = _env_int("RAG_TOP_K", 5)
    candidate_pool: int = _env_int("RAG_CANDIDATE_POOL", 18)
    vector_weight: float = _env_float("RAG_VECTOR_WEIGHT", 0.68)
    keyword_weight: float = _env_float("RAG_KEYWORD_WEIGHT", 0.32)
    use_mmr: bool = _env_bool("RAG_USE_MMR", True)
    mmr_lambda: float = _env_float("RAG_MMR_LAMBDA", 0.62)
    short_query_keyword_boost: float = _env_float("RAG_SHORT_QUERY_KW_BOOST", 0.18)

    # Misc
    database_url: str | None = os.getenv("DATABASE_URL")
    offline_mode: bool = _env_bool("METHANEGUARD_OFFLINE_MODE", False)


def get_settings() -> CopilotSettings:
    return CopilotSettings()
