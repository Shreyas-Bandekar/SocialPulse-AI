# SocialPulse AI Backend

This FastAPI service uses the optimized LinearSVC and its matching word- and
character-level TF-IDF vectorizer from `../models/best_sentiment_model/`.
The model is loaded once during application startup. The baseline model is not
used.

## Run locally

From the project root, activate the existing virtual environment and install
the backend dependencies:

```bash
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
```

Start the API from the project root:

```bash
python -m uvicorn app.main:app --app-dir backend --reload
```

Interactive API documentation is available at <http://127.0.0.1:8000/docs>.

By default, CORS allows local frontend origins on ports 3000 and 5173. Override
them with a comma-separated environment variable, for example:

```bash
SOCIALPULSE_CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```

## Endpoints

- `GET /` — welcome message.
- `GET /health` — API and model loading status.
- `GET /api/sentiment/model-info` — model name and supported sentiment IDs.
- `POST /api/sentiment/predict` — predict the sentiment of one text string.

Whitespace-only text is rejected with HTTP 422. Predictions return the original
text, sentiment label, and class ID; no confidence score is provided.
