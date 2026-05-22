from __future__ import annotations

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.copilot.service import CopilotKnowledgeBase
from app.copilot.settings import get_settings


def main() -> None:
    settings = get_settings()
    knowledge_base = CopilotKnowledgeBase(settings)
    knowledge_base.ensure_indexed()
    sources = knowledge_base.sources()
    print(f"Indexed {sum(source.chunks for source in sources)} chunks across {len(sources)} sources.")
    print(f"Embedding model: {knowledge_base.embedding_provider.model_name}")
    print(f"Vector store: {knowledge_base.vector_store.backend_name}")


if __name__ == "__main__":
    main()
