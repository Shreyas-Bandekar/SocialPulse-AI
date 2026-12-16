import logging
import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.database import (
    Base,
    DatabaseConfigurationError,
    create_database_engine,
    get_db,
)
from app.db_models import SentimentPrediction
from app.schemas import (
    SentimentHistoryItem,
    SentimentRequest,
    SentimentResponse,
    SentimentStatsResponse,
)
from app.services.sentiment_service import (
    MODEL_NAME,
    SENTIMENT_LABELS,
    SentimentService,
)

logger = logging.getLogger(__name__)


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
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    sentiment_service = SentimentService()
    sentiment_service.load()
    app.state.sentiment_service = sentiment_service

    app.state.db_engine = None
    app.state.session_factory = None
    app.state.database_connected = False

    engine: Engine | None = None
    try:
        engine = create_database_engine()
        Base.metadata.create_all(engine)
    except (DatabaseConfigurationError, SQLAlchemyError):
        if engine is not None:
            engine.dispose()
        logger.exception(
            "PostgreSQL setup failed. The API will start in degraded mode."
        )
    else:
        app.state.db_engine = engine
        app.state.session_factory = sessionmaker(
            bind=engine,
            autoflush=False,
            expire_on_commit=False,
        )
        app.state.database_connected = True

    try:
        yield
    finally:
        if app.state.db_engine is not None:
            app.state.db_engine.dispose()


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
    database_connected = getattr(request.app.state, "database_connected", False)
    return {
        "status": (
            "ok" if model_loaded and database_connected else "degraded"
        ),
        "model_loaded": model_loaded,
        "database_connected": database_connected,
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
    db: Session | None = Depends(get_db),
) -> SentimentResponse:
    if db is None:
        raise HTTPException(
            status_code=503,
            detail="PostgreSQL is not available. Check the API health status.",
        )

    sentiment_service: SentimentService | None = getattr(
        request.app.state, "sentiment_service", None
    )
    if sentiment_service is None or not sentiment_service.is_loaded:
        raise HTTPException(
            status_code=503,
            detail="The sentiment model is not available.",
        )

    sentiment_id, sentiment = sentiment_service.predict(prediction_request.text)
    prediction = SentimentPrediction(
        input_text=prediction_request.text,
        sentiment_label=sentiment,
        sentiment_id=sentiment_id,
    )
    db.add(prediction)
    try:
        db.commit()
        db.refresh(prediction)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Could not save the sentiment prediction to PostgreSQL.")
        raise HTTPException(
            status_code=503,
            detail="The prediction could not be saved because PostgreSQL is unavailable.",
        ) from exc

    return SentimentResponse(
        text=prediction_request.text,
        sentiment=sentiment,
        sentiment_id=sentiment_id,
        prediction_id=prediction.id,
    )


@app.get(
    "/api/sentiment/history",
    response_model=list[SentimentHistoryItem],
)
def sentiment_history(
    db: Session | None = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[SentimentHistoryItem]:
    if db is None:
        raise HTTPException(
            status_code=503,
            detail="PostgreSQL is not available. Check the API health status.",
        )

    statement = (
        select(SentimentPrediction)
        .order_by(
            SentimentPrediction.created_at.desc(),
            SentimentPrediction.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    )
    try:
        predictions = db.scalars(statement).all()
    except SQLAlchemyError as exc:
        logger.exception("Could not retrieve sentiment prediction history.")
        raise HTTPException(
            status_code=503,
            detail="Prediction history is unavailable because PostgreSQL is unavailable.",
        ) from exc

    return [
        SentimentHistoryItem(
            prediction_id=prediction.id,
            text=prediction.input_text,
            sentiment=prediction.sentiment_label,
            sentiment_id=prediction.sentiment_id,
            created_at=prediction.created_at,
        )
        for prediction in predictions
    ]


@app.get(
    "/api/sentiment/stats",
    response_model=SentimentStatsResponse,
)
def sentiment_stats(
    db: Session | None = Depends(get_db),
) -> SentimentStatsResponse:
    if db is None:
        raise HTTPException(
            status_code=503,
            detail="PostgreSQL is not available. Check the API health status.",
        )

    statement = select(
        SentimentPrediction.sentiment_label,
        func.count(SentimentPrediction.id),
    ).group_by(SentimentPrediction.sentiment_label)
    try:
        results = db.execute(statement).all()
    except SQLAlchemyError as exc:
        logger.exception("Could not retrieve sentiment prediction statistics.")
        raise HTTPException(
            status_code=503,
            detail="Sentiment statistics are unavailable because PostgreSQL is unavailable.",
        ) from exc

    counts = {label: 0 for label in SENTIMENT_LABELS.values()}
    for label, count in results:
        counts[label] = count

    return SentimentStatsResponse(
        total_predictions=sum(counts.values()),
        negative=counts["negative"],
        neutral=counts["neutral"],
        positive=counts["positive"],
    )
