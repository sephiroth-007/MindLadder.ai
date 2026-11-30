# Architecture Diagram

The Kids Creativity Card Engine encourages creativity through a server-driven 6-step card flow with deterministic routing and privacy-preserving telemetry.

```mermaid
flowchart LR
  Web["Web App (React + Vite)\n:5173"] -->|HTTP JSON| API["Backend API (FastAPI)\n:8000"]
  API -->|psycopg 3 pool| DB[("PostgreSQL 16\nsessions, events, views")]
  Content["Content Bank\ncontent/*.json"] -->|loaded at startup| API
  API -->|get_image| Img["Image Fetcher\nbackend/images/"]
  Img -->|allowlist + cache| Curated["NASA / Wikimedia / Pexels\n+ SVG fallback"]
  API -->|1 call, 8s timeout| Gemini["Gemini Flash\n(garnish only)"]
```

