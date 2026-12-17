# SocialPulse AI Backend

This FastAPI service uses the optimized LinearSVC and its matching word- and
character-level TF-IDF vectorizer from `../models/best_sentiment_model/`.
The model is loaded once during application startup. Predictions are stored in
the existing `socialpulse_ai` PostgreSQL database; the baseline model is not
used.

## Run locally

From the project root, activate the existing virtual environment, install the
backend dependencies, and create your local configuration file:

```bash
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp .env.example .env
```

Edit `.env` and replace the username and password placeholders with your local
PostgreSQL login. Do not commit `.env` or share its contents. The database name
`socialpulse_ai` already exists; the API does not create databases. At startup,
the API creates the `sentiment_predictions` table if it is missing, without
replacing an existing table.

Start the API from the project root:

```bash
python -m uvicorn app.main:app --app-dir backend --reload
```

Interactive API documentation is available at <http://127.0.0.1:8000/docs>.
If PostgreSQL is unavailable or `.env` is not configured, the API starts in
degraded mode: health reports the database status, and database-backed routes
return HTTP 503.

By default, CORS allows local frontend origins on ports 3000 and 5173. Override
them with a comma-separated environment variable, for example:

```bash
SOCIALPULSE_CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```

## Endpoints

- `GET /` — welcome message.
- `GET /health` — API and model loading status.
- `GET /api/sentiment/model-info` — model name and supported sentiment IDs.
- `POST /api/sentiment/predict` — predict sentiment and store the result.
- `GET /api/sentiment/history` — return recent predictions (`limit` and
  `offset` query parameters).
- `GET /api/sentiment/stats` — return counts for each sentiment.
- `GET /api/bluesky/search` — search public Bluesky posts.
- `GET /api/bluesky/feed` — fetch fresh posts with sentiment and collection status.
- `POST /api/bluesky/collect` — collect public posts and store sentiment.
- `GET /api/bluesky/posts` — return collected Bluesky posts.
- `GET /api/bluesky/stats` — return Bluesky collection statistics.
- `GET /api/bluesky/status` — return the latest collection-run status.

Whitespace-only text is rejected with HTTP 422. Predictions return the original
text, sentiment label, class ID, and database prediction ID. No confidence
score is provided because the LinearSVC model does not return calibrated
probabilities.
