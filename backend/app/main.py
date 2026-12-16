import os
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from app.schemas import SentimentRequest, SentimentResponse
from app.services.sentiment_service import (
    MODEL_NAME,
    SENTIMENT_LABELS,
    SentimentService,
)


def _allowed_origins() -> list[str]:
    configured_origins = os.getenv("SOCIALPULSE_CORS_ORIGINS")
    if configured_origins is None:
        return [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    return [
        origin.strip()
        for origin in configured_origins.split(",")
        if origin.strip()
    ]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    sentiment_service = SentimentService()
    sentiment_service.load()
    app.state.sentiment_service = sentiment_service
    yield


app = FastAPI(
    title="SocialPulse AI API",
    description="Sentiment analysis API powered by the optimized SocialPulse model.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/")
def welcome() -> dict[str, str]:
    return {"message": "Welcome to the SocialPulse AI API"}


@app.get("/health")
def health(request: Request) -> dict[str, str | bool]:
    sentiment_service: SentimentService | None = getattr(
        request.app.state, "sentiment_service", None
    )
    model_loaded = sentiment_service is not None and sentiment_service.is_loaded
    return {
        "status": "ok" if model_loaded else "unavailable",
        "model_loaded": model_loaded,
    }


@app.get("/api/sentiment/model-info")
def model_info() -> dict[str, object]:
    return {
        "model_name": MODEL_NAME,
        "supported_sentiments": [
            {"id": class_id, "label": label}
            for class_id, label in SENTIMENT_LABELS.items()
        ],
    }


@app.post(
    "/api/sentiment/predict",
    response_model=SentimentResponse,
)
def predict_sentiment(
    prediction_request: SentimentRequest,
    request: Request,
) -> SentimentResponse:
    sentiment_service: SentimentService | None = getattr(
        request.app.state, "sentiment_service", None
    )
    if sentiment_service is None or not sentiment_service.is_loaded:
        raise HTTPException(
            status_code=503,
            detail="The sentiment model is not available.",
        )

    sentiment_id, sentiment = sentiment_service.predict(prediction_request.text)
    return SentimentResponse(
        text=prediction_request.text,
        sentiment=sentiment,
        sentiment_id=sentiment_id,
    )
