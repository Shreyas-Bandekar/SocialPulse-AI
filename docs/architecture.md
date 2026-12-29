# SocialPulse AI System Architecture

## Current application

```mermaid
flowchart LR
    Browser["Browser"]
    Frontend["React + Vite<br/>Environmental status<br/>Bluesky post explorer"]
    API["FastAPI<br/>GET /health<br/>GET /api/bluesky/search"]
    Bluesky["Bluesky public search API"]
    PostgreSQL["PostgreSQL<br/>connection health only"]
    Browser --> Frontend
    Frontend -->|"HTTP / JSON"| API
    API -->|"keyword search + cursor"| Bluesky
    API -->|"connection check"| PostgreSQL
```

The Bluesky search integration returns public post text and metadata. No
environmental hazard, image, multimodal, or sentiment predictions are produced.
The PostgreSQL connection is checked at startup, but the current application
does not persist search results or create new domain tables.

## Research direction

The target system will combine environmental hazard detection from text and
images with public sentiment analysis and a dashboard of supported environmental
insights. Those analysis modules require the replacement datasets, notebooks,
and validated model artifacts. The sentiment-only artifacts currently in the
repository are preserved but are not loaded by the application.
