# SocialPulse AI

SocialPulse AI is a web-based social media analytics platform for sentiment analysis and public Bluesky post exploration. It combines a React dashboard, FastAPI backend, PostgreSQL storage, and a production-trained LinearSVC sentiment model.

## Overview

Users can analyze text, review sentiment statistics and history, and explore public Bluesky posts by keyword or hashtag. The platform displays sentiment for fetched posts and saves only posts selected by the user.

## Implemented features

- Text sentiment analysis with positive, neutral, and negative classifications.
- Dashboard statistics, prediction history, pie chart, and bar chart.
- Bluesky keyword and hashtag search.
- Sentiment filtering, sorting, and cursor-based pagination.
- Post engagement details and collection status.
- Selected-post collection with duplicate prevention.
- PostgreSQL persistence for predictions, collected posts, and collection runs.

## Architecture

<p align="center">
  <img src="docs/images/architecture.svg" alt="SocialPulse AI system architecture" width="900">
</p>

The diagram shows React and Vite communicating with FastAPI, the runtime sentiment pipeline, PostgreSQL storage, live Bluesky data retrieval, and the separate offline model-development workflow.

- [Editable Mermaid architecture source](docs/architecture.md)
- [Detailed project reference](docs/project-details.md)
- [Mentor discussion guide](docs/mentor-guide.md) for a presentation-ready
  overview, workflow walkthrough, and likely questions.

## Technology stack

| Area | Technology |
| --- | --- |
| Frontend | React, Vite, CSS, Axios, Recharts |
| Backend | Python, FastAPI, SQLAlchemy |
| Database | PostgreSQL |
| Machine learning | scikit-learn, joblib, LinearSVC, word/character TF-IDF |
| External data | Bluesky public API, httpx |
| Testing | pytest, Oxlint, Vite build |

## Machine learning

The offline workflow uses the raw and processed datasets under [datasets/](datasets/) and four notebooks in [notebooks/](notebooks/). Data cleaning and exploratory analysis are followed by baseline and advanced model comparison.

The production pipeline combines word-level and character-level TF-IDF features with a tuned LinearSVC:

| Metric | Result |
| --- | --- |
| Test accuracy | 70.61% |
| Macro F1 | 70.88% |

The model classifies text as negative, neutral, or positive. It does not provide calibrated confidence scores.

## Quick start

Prerequisites: Python 3.13-compatible environment, Node.js and npm, PostgreSQL, and Git.

```bash
# Backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp .env.example .env
python -m uvicorn app.main:app --app-dir backend --reload
```

Create the PostgreSQL database first and set `DATABASE_URL` in `.env`.

In a second terminal:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

- Frontend: <http://127.0.0.1:5173>
- API: <http://127.0.0.1:8000>
- Swagger API documentation: <http://127.0.0.1:8000/docs>

Environment examples are in [.env.example](.env.example) and [frontend/.env.example](frontend/.env.example). Keep database credentials and author hash salts private.

## How to use

1. Open the dashboard.
2. Enter text in the Sentiment Analyzer.
3. Review statistics and prediction history.
4. Open the Bluesky Explorer.
5. Search by keyword or hashtag, then filter or sort the feed.
6. Select and collect posts you want to persist.

## Current limitations

- Model accuracy is approximately 70.61%, so predictions are not guaranteed to be correct.
- The API returns classifications, not calibrated confidence probabilities.
- Collected Bluesky analytics cover selected posts, not all public Bluesky activity.
- Historical datasets and live Bluesky data are separate sources.

## Future scope

- Trending Topics and Keyword Analytics.
- Additional time-based and engagement analytics.
- NetworkX-based social network analysis.
- Expanded topic, time-range, and import/export features.

These features are planned and are not currently implemented.

## Project reference

See [docs/project-details.md](docs/project-details.md) for the API routes, database models, environment variables, project structure, and test commands.
