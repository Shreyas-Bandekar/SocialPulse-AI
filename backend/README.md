# SocialPulse AI Backend

The FastAPI backend currently provides:

- `GET /` — API welcome message.
- `GET /health` — API, PostgreSQL connection, and analysis-availability status.
- `GET /api/bluesky/search` — search public Bluesky posts with cursor pagination.

Search returns public post text and metadata only. It does not classify hazards,
analyze images, combine modalities, or predict sentiment. Those features await
the replacement research datasets and models.

## Run locally

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp .env.example .env
python -m uvicorn app.main:app --app-dir backend --reload
```

Set `DATABASE_URL` in `.env` to a local PostgreSQL connection. The API starts in
degraded mode if PostgreSQL is unavailable; public Bluesky search still works.
The current application does not write or migrate database tables. Existing
database tables, if any, are not dropped.

Interactive API documentation is available at <http://127.0.0.1:8000/docs>.

By default, CORS allows local frontend origins on ports 3000 and 5173. Override
them with a comma-separated `SOCIALPULSE_CORS_ORIGINS` value.

## Tests

From the repository root:

```bash
PYTHONPATH=backend python -m pytest backend/tests -q
```
