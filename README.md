# SocialPulse AI

SocialPulse AI is a web-based social media analytics platform for sentiment analysis and public Bluesky post exploration. It combines a trained machine-learning classifier with a FastAPI backend, PostgreSQL persistence, and a React dashboard.

## Project overview

The project turns short social media text into a three-class sentiment result: positive, neutral, or negative. Sentiment analysis helps students and analysts summarize the tone of opinions at scale instead of reading every item individually.

The Bluesky integration adds live public-post discovery. Users can search by keyword or hashtag, inspect a page of public results, filter and sort the results, and collect selected posts in PostgreSQL for later analysis. Fetched posts that are not selected are not stored.

## Key features

### Implemented

- Sentiment analysis for user-entered text.
- Dashboard with health, count, and status summaries.
- Positive, neutral, and negative sentiment statistics.
- Pie and bar charts rendered with Recharts.
- Paginated prediction history.
- Bluesky keyword and hashtag search.
- Dedicated Bluesky Explorer with sentiment filtering and sorting.
- Public-post engagement and pagination details.
- Selected-post collection with duplicate prevention by post URI.
- PostgreSQL persistence for predictions and collected posts.

### Planned

- Trending Topics and Keyword Analytics.
- Additional time-based and engagement analytics.
- NetworkX-based social network analysis.
- Topic/time-range filtering and CSV import are also future extensions.

These features are not implemented in the current application.

## System architecture

![SocialPulse AI system architecture](docs/images/architecture.svg)

The editable Mermaid source is available in [docs/architecture.md](docs/architecture.md).

The architecture has the following layers:

- **User:** a browser using the React application.
- **Frontend:** React and Vite views communicate with the backend through Axios.
- **Backend:** FastAPI routes implement health, prediction, history, statistics, and Bluesky collection services.
- **Machine learning:** FastAPI loads a tuned LinearSVC and matching FeatureUnion TF-IDF vectorizer at startup.
- **Database:** PostgreSQL stores text predictions, collected Bluesky posts, and collection-run metadata.
- **External service:** the Bluesky public search API supplies live public post pages and cursors.
- **Offline development:** notebooks process datasets and generate model artifacts; they are separate from live API requests.

## Technology stack

| Technology | Role |
| --- | --- |
| React 19 + Vite | Browser application and dashboard views |
| CSS | Existing application styling |
| Axios | Frontend HTTP communication |
| Recharts | Pie and bar charts |
| Python + FastAPI | REST API and application services |
| SQLAlchemy | PostgreSQL ORM and table management |
| PostgreSQL | Persistent prediction and Bluesky collection storage |
| scikit-learn | LinearSVC and TF-IDF feature processing |
| joblib | Loading and using production model artifacts |
| httpx | Bluesky public API HTTP client |
| pytest | Backend test runner |

## Machine learning methodology

The model-development datasets are stored under [datasets/](datasets/). The raw sources include `Tweets.csv`, `TweetEval_Sentiment.csv`, and `bluesky_posts.csv`; cleaned and combined datasets are under `datasets/processed/`.

The workflow is documented in four notebooks:

1. [01_Data_Cleaning.ipynb](notebooks/01_Data_Cleaning.ipynb)
2. [02_Exploratory_Data_Analysis.ipynb](notebooks/02_Exploratory_Data_Analysis.ipynb)
3. [03_Sentiment_Analysis_Model.ipynb](notebooks/03_Sentiment_Analysis_Model.ipynb)
4. [04_Advanced_Model_Comparison.ipynb](notebooks/04_Advanced_Model_Comparison.ipynb)

The workflow covers raw-data cleaning, exploratory analysis, a baseline sentiment model, and comparison of advanced configurations. The production setup uses word-level and character-level TF-IDF features combined with a `FeatureUnion`, then passes them to a tuned `LinearSVC`.

| Metric | Result |
| --- | --- |
| Test Accuracy | 70.61% |
| Macro F1 | 70.88% |

The production artifacts are under [models/best_sentiment_model/](models/best_sentiment_model/). FastAPI loads `sentiment_model.joblib` and `tfidf_vectorizer.joblib` once during application startup.

The model returns one of three class labels: negative (0), neutral (1), or positive (2). The API does not return a calibrated confidence score.

## Project structure

```text
backend/
  app/
    main.py
    database.py
    db_models.py
    schemas.py
    services/
      sentiment_service.py
      bluesky_service.py
  tests/
frontend/
  src/
    api/
    components/
    App.jsx
    navigation.js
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
requirements-model-verification.txt
```

- `backend/app/main.py` defines FastAPI routes and lifespan setup.
- `backend/app/db_models.py` defines the SQLAlchemy database models.
- `backend/app/services/sentiment_service.py` loads and executes the sentiment pipeline.
- `backend/app/services/bluesky_service.py` calls and normalizes Bluesky public API responses.
- `frontend/src/components/` contains dashboard, chart, history, analyzer, and Bluesky views.
- `notebooks/` contains the offline data and model-development workflow.
- `datasets/` contains raw, cleaned, and combined data.
- `docs/` contains architecture documentation and its rendered image.

## Database design

The application uses three SQLAlchemy models:

### `sentiment_predictions`

Stores direct text analyses:

- `id`
- `input_text`
- `sentiment_label`
- `sentiment_id`
- `created_at`

The database constrains sentiment IDs to 0, 1, and 2 and requires their labels to match.

### `collected_bluesky_posts`

Stores user-selected public posts:

- `uri` (unique)
- `cid`
- `text`
- `author_hash`
- `post_created_at`
- like, repost, and reply counts
- language
- source platform
- sentiment label and ID
- search query
- collection timestamp

The unique URI constraint prevents duplicate collection, with application-level duplicate handling also used.

### `bluesky_collection_runs`

Stores collection-run metadata:

- query
- status
- searched, collected, and duplicate counts
- cursor
- start and finish timestamps
- error message

No SQL foreign key relationship exists between the tables.

The API creates missing tables on startup. It does not create the PostgreSQL database itself.

## API documentation

Interactive Swagger documentation is available at <http://127.0.0.1:8000/docs> when the backend is running.

### Core API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Welcome message |
| `GET` | `/health` | Report model and database status |
| `GET` | `/api/sentiment/model-info` | Report model name and supported label IDs |
| `POST` | `/api/sentiment/predict` | Analyze text and persist a prediction |
| `GET` | `/api/sentiment/history?limit=50&offset=0` | Retrieve prediction history |
| `GET` | `/api/sentiment/stats` | Aggregate prediction counts |

Prediction request:

```json
{
  "text": "I absolutely love this new product!"
}
```

Prediction response fields include `text`, `sentiment`, `sentiment_id`, and `prediction_id`. Empty text is rejected.

### Bluesky API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/bluesky/search` | Search public posts; supports `query`, `limit`, and `cursor` |
| `GET` | `/api/bluesky/feed` | Fetch public posts with runtime sentiment and collection status |
| `POST` | `/api/bluesky/collect` | Persist selected posts and record a collection run |
| `GET` | `/api/bluesky/posts?limit=50&offset=0` | Retrieve collected posts |
| `GET` | `/api/bluesky/stats` | Retrieve collected-post sentiment totals and run count |
| `GET` | `/api/bluesky/status` | Retrieve the latest collection-run status |

`/api/bluesky/collect` accepts `query`, optional `limit` and `cursor`, optional `uris`, and optional complete `posts`. Important response fields include `run_id`, `status`, `searched_count`, `collected_count`, `duplicate_count`, `cursor`, and `posts`.

## Installation and setup

### Prerequisites

- Python 3.13 or a compatible environment for the existing scikit-learn artifacts.
- Node.js and npm.
- PostgreSQL.
- Git.

Create the PostgreSQL database before starting the application. The database name in this repository's setup is `socialpulse_ai`.

### Backend setup

From the project root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp .env.example .env
```

Edit `.env` and set a PostgreSQL URL. Do not replace an existing local `.env` that contains your configuration.

Start the backend:

```bash
python -m uvicorn app.main:app --app-dir backend --reload
```

### Frontend setup

In a separate terminal:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

The frontend defaults to `http://127.0.0.1:8000` even if no frontend environment file exists.

## Environment variables

The root `.env.example` documents variables used by the backend:

| Variable | Purpose | Example placeholder |
| --- | --- | --- |
| `DATABASE_URL` | PostgreSQL SQLAlchemy connection URL | `postgresql+psycopg://USER:PASSWORD@127.0.0.1:5432/socialpulse_ai` |
| `BLUESKY_API_BASE_URL` | Bluesky API base URL | `https://api.bsky.app` |
| `BLUESKY_REQUEST_TIMEOUT_SECONDS` | HTTP timeout in seconds | `15` |
| `BLUESKY_AUTHOR_HASH_SALT` | Local salt used to hash author identifiers | `replace-with-a-local-random-salt` |

The frontend uses:

| Variable | Purpose | Example |
| --- | --- | --- |
| `VITE_API_BASE_URL` | FastAPI base URL | `http://127.0.0.1:8000` |

Keep database passwords, personal tokens, and the author hash salt private. The CORS origins variable is also read by the backend when configured, but it is not required in `.env.example`.

## Running the application

1. Start PostgreSQL and ensure the `socialpulse_ai` database exists.
2. Start FastAPI: <http://127.0.0.1:8000>
3. Start Vite: <http://127.0.0.1:5173>
4. Open Swagger documentation at <http://127.0.0.1:8000/docs>

The backend can start in degraded mode if PostgreSQL is unavailable, but database-backed endpoints return a service-unavailable response.

## How to use SocialPulse AI

1. Open the dashboard overview.
2. Enter text in the Sentiment Analyzer and run the analysis.
3. Review updated sentiment statistics and charts.
4. Open Prediction History to inspect saved analyses.
5. Open the Bluesky Explorer.
6. Search with a keyword or a hashtag such as `#opensource`.
7. Review public-post sentiment, engagement, and collection status.
8. Apply the sentiment filter or sort order.
9. Select one or more posts and collect them in PostgreSQL.

## Testing

Run backend tests from the repository root:

```bash
PYTHONPATH=backend .venv/bin/pytest backend/tests -q
```

Run frontend checks:

```bash
npm --prefix frontend run lint
npm --prefix frontend run build
```

Test results should be rechecked after code changes. The documentation-only task does not alter application behavior.

## Current limitations

- The production model reports approximately 70.61% test accuracy and 70.88% macro F1; individual predictions are not guaranteed to be correct.
- The model returns a class label, not a calibrated confidence probability.
- Collected Bluesky analytics represent selected posts, not all public activity on Bluesky.
- Historical sentiment data and live Bluesky data are distinct sources.
- Trending Topics and Keyword Analytics are planned and not currently implemented.
- Model performance depends on the data and domain used during offline training.

## Future enhancements

- Implement Trending Topics and Keyword Analytics.
- Add time-range and date-based reporting.
- Add richer engagement and collection trends.
- Explore NetworkX-based social-network analysis.
- Add broader data import and export workflows.

## Author / project information

SocialPulse AI is a college project implementation maintained as a FastAPI, React, PostgreSQL, and scikit-learn application.
