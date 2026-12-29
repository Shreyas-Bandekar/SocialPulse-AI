# SocialPulse AI Frontend

The React + Vite frontend currently provides an environmental research landing
page and a Bluesky public-post search interface. It displays no analysis
predictions or fabricated environmental statistics.

## Run locally

From this directory:

```bash
npm install
cp .env.example .env
npm run dev
```

The frontend runs at <http://127.0.0.1:5173>. Run the FastAPI backend separately
at <http://127.0.0.1:8000>. `VITE_API_BASE_URL` can override the API address;
database credentials do not belong in frontend environment variables.

## Current capability status

Public Bluesky text and post metadata can be searched by keyword. Environmental
hazard detection, image analysis, multimodal analysis, sentiment analysis,
post persistence, and analytical charts are not yet implemented.

Run frontend checks from the repository root:

```bash
npm --prefix frontend run lint
npm --prefix frontend run build
```
