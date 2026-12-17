# SocialPulse AI

SocialPulse AI is a sentiment-analysis project for social media text. Its current
version combines a trained machine-learning model, a FastAPI backend, PostgreSQL
storage, and a React dashboard.

## What is available

- Data cleaning and exploratory analysis notebooks.
- Baseline and optimized sentiment-model experiments.
- A saved, optimized **LinearSVC** model and its matching word- and
  character-level TF-IDF vectorizer.
- A FastAPI service that loads the optimized model once at startup, predicts
  sentiment, and stores predictions in PostgreSQL.
- A React dashboard for sentiment analysis, statistics, charts, and prediction
  history.

The API uses the optimized model only. The baseline model is retained as a
separate project artifact and is not used by the API. The current model does
not return a confidence score.

## Sentiment labels

| ID | Label |
| ---: | --- |
| 0 | Negative |
| 1 | Neutral |
| 2 | Positive |

## Project structure

```text
backend/
  app/
    main.py
    schemas.py
    database.py
    db_models.py
    services/
frontend/
  src/
    api/
    components/
models/
  best_sentiment_model/
  baseline/
notebooks/
datasets/
.env.example
requirements-model-verification.txt
```

The backend dependencies are listed in `backend/requirements.txt`; frontend
dependencies and scripts are in `frontend/package.json`.

## Requirements

- Python 3.13 and the existing project virtual environment (`.venv`).
- Node.js and npm.
- PostgreSQL with a database named `socialpulse_ai`.

The API does not create the PostgreSQL database. It creates the
`sentiment_predictions` table at startup if that table is missing.

## Run locally

Run the backend and frontend in separate terminals from the project root.

### 1. Configure and start the backend

Activate the virtual environment and install backend dependencies:

```bash
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
```

On the first setup only, create a local environment file from the example:

```bash
cp .env.example .env
```

Edit `.env` and set `DATABASE_URL` to your PostgreSQL connection. Keep the
credentials private; `.env` is ignored by Git. Do not replace an existing
`.env` file when it already contains your local configuration.

Start the API from the project root:

```bash
python -m uvicorn app.main:app --app-dir backend --reload
```

- API: <http://127.0.0.1:8000>
- Interactive API documentation: <http://127.0.0.1:8000/docs>

### 2. Configure and start the frontend

In a second terminal:

```bash
cd frontend
npm install
```

On the first setup only, create the frontend environment file:

```bash
cp .env.example .env
```

`VITE_API_BASE_URL` defaults to `http://127.0.0.1:8000`. Start the dashboard:

```bash
npm run dev
```

Open <http://127.0.0.1:5173>. The frontend `.env` should contain only frontend
configuration; never put database credentials there.

## API endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | API welcome message |
| `GET` | `/health` | API, model, and database status |
| `GET` | `/api/sentiment/model-info` | Model name and supported labels |
| `POST` | `/api/sentiment/predict` | Predict sentiment and save the result |
| `GET` | `/api/sentiment/history` | Retrieve saved predictions |
| `GET` | `/api/sentiment/stats` | Retrieve sentiment counts |

Example prediction request:

```json
{
  "text": "I absolutely love this new product!"
}
```

The response includes the original text, sentiment label, sentiment ID, and
database prediction ID. Empty or whitespace-only text is rejected. No
confidence score is returned.

## Development checks

From the project root:

```bash
npm --prefix frontend run lint
npm --prefix frontend run build
```

If the API health response is degraded, check that PostgreSQL is running and
that `DATABASE_URL` in the root `.env` points to the existing `socialpulse_ai`
database. The API can start without PostgreSQL, but database-backed endpoints
will be unavailable.

## Bluesky live data collection

The dashboard includes a dedicated Bluesky Explorer page for read-only public
Bluesky discovery. It supports searching, fetching, sentiment filtering,
cursor pagination, engagement details, refreshes, and selected-post collection.
Configure the optional Bluesky variables in `.env`:

```text
BLUESKY_API_BASE_URL=https://api.bsky.app
BLUESKY_REQUEST_TIMEOUT_SECONDS=15
BLUESKY_AUTHOR_HASH_SALT=replace-with-a-local-random-salt
```

Bluesky endpoints:

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/bluesky/search` | Search public posts |
| `GET` | `/api/bluesky/feed` | Fetch fresh posts with sentiment and collection status |
| `POST` | `/api/bluesky/collect` | Search and persist posts with sentiment |
| `GET` | `/api/bluesky/posts` | Retrieve collected posts |
| `GET` | `/api/bluesky/stats` | Retrieve collected-post sentiment and run counts |
| `GET` | `/api/bluesky/status` | Retrieve the latest collection-run status |

Topic and time-range filtering, trending-topic analytics, network analysis,
and CSV upload remain future extensions.
