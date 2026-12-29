import logging
import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.database import Base, DatabaseConfigurationError, create_database_engine
from app.schemas import BlueskySearchPostResponse, BlueskySearchResult
from app.services.bluesky_service import (
    BlueskyAccessDeniedError,
    BlueskyAPIError,
    BlueskyCursorError,
    BlueskyRateLimitError,
    BlueskyService,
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
    app.state.db_engine = None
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
        app.state.database_connected = True

    try:
        yield
    finally:
        if app.state.db_engine is not None:
            app.state.db_engine.dispose()


app = FastAPI(
    title="SocialPulse AI API",
    description=(
        "Environmental social media analytics API. Environmental hazard, "
        "image, multimodal, and sentiment analysis are not configured yet."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Content-Type"],
)


@app.get("/")
def welcome() -> dict[str, str]:
    return {"message": "Welcome to the SocialPulse AI environmental analytics API"}


@app.get("/health")
def health() -> dict[str, object]:
    database_connected = getattr(app.state, "database_connected", False)
    return {
        "status": "ok" if database_connected else "degraded",
        "database_connected": database_connected,
        "environmental_analysis_available": False,
    }


@app.get(
    "/api/bluesky/search",
    response_model=BlueskySearchResult,
)
def search_bluesky_posts(
    query: str = Query(min_length=1, max_length=200),
    limit: int = Query(default=25, ge=1, le=100),
    cursor: str | None = Query(default=None, min_length=1, max_length=500),
) -> BlueskySearchResult:
    normalized_query = query.strip()
    if not normalized_query:
        raise HTTPException(
            status_code=422,
            detail="Query must not be empty or whitespace-only.",
        )

    try:
        result = BlueskyService().search(normalized_query, limit, cursor)
    except BlueskyRateLimitError as exc:
        raise HTTPException(
            status_code=429,
            detail=str(exc),
            headers={"Retry-After": exc.retry_after} if exc.retry_after else None,
        ) from exc
    except BlueskyCursorError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except BlueskyAccessDeniedError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except BlueskyAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return BlueskySearchResult(
        cursor=result["cursor"],
        posts=[
            BlueskySearchPostResponse(**post)
            for post in result["posts"]
        ],
        has_more=result["has_more"],
        fetched_count=result["fetched_count"],
        error_message=result["error_message"],
    )
