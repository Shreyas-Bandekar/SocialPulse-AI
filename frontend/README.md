# SocialPulse AI Frontend

The dashboard is a React app built with Vite, Tailwind CSS, Axios, and Recharts.
It reads prediction history and sentiment counts from the FastAPI backend.

## Run locally

From the project root:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

The frontend runs at <http://127.0.0.1:5173>. Keep the FastAPI backend running
in a separate terminal at <http://127.0.0.1:8000>. The API address is configured
with `VITE_API_BASE_URL` in the local `.env` file. No database credentials
belong in frontend environment variables.

## Dashboard features

- Prediction totals by sentiment.
- Text sentiment analysis with the saved prediction ID.
- Sentiment distribution pie and bar charts.
- Recent prediction history with loading and error messages.

The current backend does not return a confidence score, so the dashboard does
not invent or display one.
