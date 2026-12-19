# SocialPulse AI Project Reference

This document contains implementation details that support the concise root [README](../README.md).

## Project structure

```text
backend/
  app/
    main.py
    database.py
    db_models.py
    schemas.py
    services/
  tests/
frontend/
  src/
    api/
    components/
models/
  baseline/
  best_sentiment_model/
notebooks/
datasets/
  raw/
  processed/
docs/
.env.example
frontend/.env.example
backend/requirements.txt
frontend/package.json
```

- `backend/app/main.py` defines FastAPI routes and application startup.
- `backend/app/db_models.py` defines the SQLAlchemy database models.
- `backend/app/services/sentiment_service.py` loads and runs the sentiment model.
- `backend/app/services/bluesky_service.py` retrieves and normalizes public Bluesky posts.
- `frontend/src/components/` contains the dashboard, charts, history, analyzer, and Bluesky views.

## Database models

The API creates missing tables on startup but does not create the PostgreSQL database.

### `sentiment_predictions`

Stores direct text analyses:

- `id`
- `input_text`
- `sentiment_label`
- `sentiment_id`
- `created_at`

Sentiment IDs are 0 for negative, 1 for neutral, and 2 for positive. Database constraints require each label to match its ID.

### `collected_bluesky_posts`

Stores user-selected public posts:

- unique `uri`
- `cid`
- post text and author hash
- creation time
- like, repost, and reply counts
- language
- source platform
- sentiment label and ID
- search query
- collection time

The unique URI constraint and application duplicate checks prevent repeated collection.

### `bluesky_collection_runs`

Stores collection-run metadata:

- query
- status
- searched, collected, and duplicate counts
- pagination cursor
- start and finish times
- error message

The tables do not use foreign keys between them.

## API endpoints

Interactive documentation is available at <http://127.0.0.1:8000/docs>.

### Sentiment API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Welcome message |
| `GET` | `/health` | Report model and database status |
| `GET` | `/api/sentiment/model-info` | Report model name and supported labels |
| `POST` | `/api/sentiment/predict` | Analyze text and save a prediction |
| `GET` | `/api/sentiment/history` | Retrieve prediction history |
| `GET` | `/api/sentiment/stats` | Aggregate prediction counts |

Example prediction request:

```json
{
  "text": "I absolutely love this new product!"
}
```

The prediction response includes `text`, `sentiment`, `sentiment_id`, and `prediction_id`.

### Bluesky API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/bluesky/search` | Search public posts |
| `GET` | `/api/bluesky/feed` | Fetch posts with sentiment and collection status |
| `POST` | `/api/bluesky/collect` | Persist selected posts and record a collection run |
| `GET` | `/api/bluesky/posts` | Retrieve collected posts |
| `GET` | `/api/bluesky/stats` | Aggregate collected-post sentiment and run totals |
| `GET` | `/api/bluesky/status` | Retrieve the latest collection-run status |

## Environment variables

### Backend

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | PostgreSQL SQLAlchemy connection URL |
| `BLUESKY_API_BASE_URL` | Bluesky public API base URL |
| `BLUESKY_REQUEST_TIMEOUT_SECONDS` | HTTP timeout in seconds |
| `BLUESKY_AUTHOR_HASH_SALT` | Local salt used to hash author identifiers |
| `SOCIALPULSE_CORS_ORIGINS` | Optional comma-separated CORS origins |

Safe placeholders are provided in [.env.example](../.env.example). Do not place real passwords or personal tokens in source-controlled files.

### Frontend

| Variable | Purpose |
| --- | --- |
| `VITE_API_BASE_URL` | FastAPI base URL; defaults to `http://127.0.0.1:8000` |

The frontend example is in [frontend/.env.example](../frontend/.env.example).

## Setup details

Create PostgreSQL database `socialpulse_ai`, or use a database name that matches `DATABASE_URL`.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp .env.example .env
python -m uvicorn app.main:app --app-dir backend --reload
```

Frontend setup:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

The backend can start in degraded mode if PostgreSQL is unavailable, but database-backed endpoints will report that PostgreSQL is unavailable.

## Testing

Backend tests:

```bash
PYTHONPATH=backend .venv/bin/pytest backend/tests -q
```

Frontend checks:

```bash
npm --prefix frontend run lint
npm --prefix frontend run build
```
