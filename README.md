# SocialPulse AI

SocialPulse AI is an environmental social media analytics research platform for
environmental hazard detection and public sentiment analysis using text and
images.

## Current implementation

- React + Vite frontend for public Bluesky keyword search.
- FastAPI endpoint for Bluesky search and cursor pagination.
- PostgreSQL connection health reporting.
- Explicit UI status for analysis modules that are not implemented yet.

Environmental hazard classification, image analysis, multimodal analysis,
sentiment analysis, persistence of environmental posts, and environmental
dashboard statistics are **not implemented**. Search results are not predictions.

The datasets, models, and notebooks currently in the repository are the earlier
sentiment-analysis materials. They are retained as reference assets and are not
loaded by the current application. Replacement research materials are expected
to be added later.

## Run locally

Create a Python environment, install backend dependencies, and configure
PostgreSQL using [.env.example](.env.example):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp .env.example .env
```

Then start the backend from the repository root:

```bash
python -m uvicorn app.main:app --app-dir backend --reload
```

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

The frontend runs at <http://127.0.0.1:5173>; the API runs at
<http://127.0.0.1:8000>. Without PostgreSQL, the API starts in degraded mode;
Bluesky search remains available.

## Checks

```bash
PYTHONPATH=backend python -m pytest backend/tests -q
npm --prefix frontend run lint
npm --prefix frontend run build
```

See [backend/README.md](backend/README.md), [frontend/README.md](frontend/README.md),
and [docs/architecture.md](docs/architecture.md) for details.
