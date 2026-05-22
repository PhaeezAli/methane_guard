from __future__ import annotations

import hashlib
import math
import pickle
import re
from pathlib import Path
from typing import Protocol

from .settings import CopilotSettings


class EmbeddingProvider(Protocol):
    model_name: str
    offline_mode: bool

    def embed(self, texts: list[str]) -> list[list[float]]:
        ...


class HashEmbeddingProvider:
    """Deterministic local embeddings for tests and no-key demo mode."""

    def __init__(self, dimensions: int = 384) -> None:
        self.dimensions = dimensions
        self.model_name = "local-hash-embedding"
        self.offline_mode = True

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = re.findall(r"[a-zA-Z0-9_./-]+", text.lower())
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            weight = 1.0 + min(len(token), 16) / 16
            vector[index] += sign * weight

        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [round(value / norm, 8) for value in vector]


class SentenceTransformerEmbeddingProvider:
    """Local embeddings via sentence-transformers (no API key required)."""

    def __init__(self, settings: CopilotSettings) -> None:
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(settings.embedding_model)
        self.model_name = settings.embedding_model
        self.dimensions = self.model.get_sentence_embedding_dimension()
        self.offline_mode = False

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = self.model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
        return [vector.tolist() for vector in vectors]


def build_embedding_provider(settings: CopilotSettings) -> EmbeddingProvider:
    if settings.offline_mode:
        return HashEmbeddingProvider(dimensions=settings.embedding_dimensions)
    try:
        return SentenceTransformerEmbeddingProvider(settings)
    except Exception:
        return HashEmbeddingProvider(dimensions=settings.embedding_dimensions)


# ---------- on-disk cache ----------

class EmbeddingCache:
    """Pickle cache keyed by (model_name, corpus_fingerprint).

    First boot computes and writes; subsequent boots with the same corpus + model
    skip the embedding pass entirely.
    """

    def __init__(self, cache_dir: str) -> None:
        self.cache_dir = Path(cache_dir).expanduser()
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, model_name: str, fingerprint: str) -> Path:
        safe_model = re.sub(r"[^a-zA-Z0-9._-]+", "_", model_name)
        return self.cache_dir / f"{safe_model}__{fingerprint}.pkl"

    def get(self, model_name: str, fingerprint: str) -> list[list[float]] | None:
        path = self._path(model_name, fingerprint)
        if not path.exists():
            return None
        try:
            with path.open("rb") as handle:
                payload = pickle.load(handle)
            if isinstance(payload, list):
                return payload
        except Exception:
            return None
        return None

    def put(self, model_name: str, fingerprint: str, vectors: list[list[float]]) -> None:
        path = self._path(model_name, fingerprint)
        tmp = path.with_suffix(".pkl.tmp")
        try:
            with tmp.open("wb") as handle:
                pickle.dump(vectors, handle, protocol=pickle.HIGHEST_PROTOCOL)
            tmp.replace(path)
        except Exception:
            if tmp.exists():
                tmp.unlink()
