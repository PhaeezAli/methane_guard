# MethaneGuard Copilot RAG Architecture

MethaneGuard Copilot combines live operational context with retrieval augmented generation. Live context comes from the dashboard API, including active alerts, sensor readings, KPIs, weather, and emissions summaries. Retrieval context comes from project documentation, methane domain notes, the executive summary PDF, and architecture documents.

The intent router chooses among live dashboard answering, domain RAG, hybrid answering, and scenario guidance. Live dashboard questions should prioritize current telemetry. Domain questions should prioritize retrieved documentation. Hybrid questions should combine both, for example when a user asks why a current alert matters for ESG reporting.

The recommended production vector database is PostgreSQL with pgvector. Document chunks store content, source path, page number, section title, metadata, full-text search vectors, and OpenAI embedding vectors. The retriever should combine vector similarity with keyword search so asset IDs like COMP-01 and PIPE-4A remain easy to find.

The default embedding model is text-embedding-3-small with 1536 dimensions. The chat model is configurable through OPENAI_CHAT_MODEL. In offline demo mode, MethaneGuard uses deterministic local hash embeddings and a template answer generator so the GitHub project remains testable without an API key.
