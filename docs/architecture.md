# MethaneGuard AI Architecture

```mermaid
flowchart LR
  A[Synthetic oilfield model] --> B[Telemetry generator]
  B --> C[FastAPI ingestion and replay API]
  C --> D[Explainable anomaly scoring]
  D --> E[Geospatial leak localization]
  E --> F[Operator dashboard]
  D --> G[Emissions and value-at-risk report]
  F --> H[Alert workflow]
  G --> I[CSV export]
  J[PDF and markdown knowledge base] --> K[Embedding provider]
  K --> L[(PostgreSQL + pgvector)]
  L --> M[MethaneGuard Copilot]
  C --> M
  M --> F
```

## Data Flow

1. The backend creates a deterministic Red Mesa demo field with wellheads, pipeline segments, compressor station, separator, tank battery, fixed sensors, and one drone transect.
2. The simulator emits time-series methane readings with weather, wind direction, sensor health, pressure, and baseline drift.
3. Leak events create plume-shaped methane concentration changes based on distance, wind alignment, and wind dilution.
4. The analytics layer builds a robust per-sensor baseline, scores the latest reading, groups elevated sensors, localizes the likely release, and estimates kg/hr emissions.
5. The dashboard consumes `/api/dashboard`, shows the field map, alert workflow, telemetry replay, sensor table, and emissions report.
6. The copilot consumes `/api/chat`, routes questions to live dashboard context, domain retrieval, or hybrid answers, then returns citations and suggested follow-up questions.

## Why The Model Is Explainable

The first version intentionally uses robust statistics plus a plume model instead of a black-box neural network. That makes the demo auditable: reviewers can see how baseline, excess methane, wind, distance, and confidence combine into an alert.

## Copilot RAG Layer

The RAG layer uses `text-embedding-3-small` by default and stores vectors in PostgreSQL with pgvector when `DATABASE_URL` is configured. In no-key local mode, the same pipeline uses deterministic hash embeddings and an in-memory store so tests and portfolio demos remain reproducible.
