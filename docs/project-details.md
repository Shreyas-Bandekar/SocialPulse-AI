# SocialPulse AI Project Details

SocialPulse AI is an environmental social media analytics research project.
Its finalized direction is environmental hazard detection and public sentiment
analysis using text and images.

## Implemented

- React + Vite frontend.
- FastAPI backend with health status.
- Bluesky public post search and cursor pagination.
- PostgreSQL connection health check.

## Not implemented

- Environmental text hazard classification.
- Image ingestion or image hazard classification.
- Multimodal analysis.
- Sentiment analysis in relation to environmental incidents.
- Environmental post persistence, statistics, and analytics charts.

The interface identifies these modules as planned. It does not generate
placeholder predictions or hardcoded environmental counts.

## Research materials

The existing files in `datasets/processed/`, `models/`, and `notebooks/` are
legacy sentiment-analysis materials. They remain in the repository for
reference and are not used by the current API. No replacement environmental
dataset, image dataset, or research-paper references were present at the time
of this update.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Welcome message |
| `GET` | `/health` | API, database connection, and analysis availability |
| `GET` | `/api/bluesky/search` | Search public posts with pagination |

Search result records contain post text and metadata only; they contain no
predicted sentiment or hazard labels.
