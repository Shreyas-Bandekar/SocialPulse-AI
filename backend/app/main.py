import logging
import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.database import (
    Base,
    DatabaseConfigurationError,
    create_database_engine,
    get_db,
)
from app.db_models import (
    BlueskyCollectionRun,
    CollectedBlueskyPost,
    SentimentPrediction,
)
from app.schemas import (
    BlueskyCollectionResponse,
    BlueskyCollectionStatsResponse,
    BlueskyCollectionStatusResponse,
    CollectedBlueskyPostResponse,
    BlueskySearchPostResponse,
    BlueskySearchRequest,
    BlueskySearchResult,
    SentimentHistoryItem,
    SentimentRequest,
    SentimentResponse,
    SentimentStatsResponse,
)
from app.services.bluesky_service import (
    BlueskyAccessDeniedError,
    BlueskyAPIError,
    BlueskyCursorError,
    BlueskyRateLimitError,
    BlueskyService,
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


def _collected_post_response(post: CollectedBlueskyPost) -> dict[str, object]:
    return {
        "post_id": post.id,
        "uri": post.uri,
        "text": post.text,
        "author_hash": post.author_hash,
        "post_created_at": post.post_created_at,
        "like_count": post.like_count,
        "repost_count": post.repost_count,
        "reply_count": post.reply_count,
        "language": post.language,
        "source_platform": post.source_platform,
        "sentiment": post.sentiment_label,
        "sentiment_id": post.sentiment_id,
        "query": post.query,
        "collected_at": post.collected_at,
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


@app.get(
    "/api/bluesky/feed",
    response_model=BlueskySearchResult,
)
def get_bluesky_feed(
    request: Request,
    db: Session | None = Depends(get_db),
    query: str = Query(default="python", min_length=1, max_length=200),
    limit: int = Query(default=25, ge=1, le=100),
    cursor: str | None = Query(default=None, min_length=1, max_length=500),
) -> BlueskySearchResult:
    normalized_query = query.strip()
    if not normalized_query:
        raise HTTPException(
            status_code=422,
            detail="Query must not be empty or whitespace-only.",
        )

    sentiment_service: SentimentService | None = getattr(
        request.app.state, "sentiment_service", None
    )
    if sentiment_service is None or not sentiment_service.is_loaded:
        raise HTTPException(
            status_code=503,
            detail="The sentiment model is not available.",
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

    collected_uris: set[str] = set()
    if db is not None and result["posts"]:
        uris = [post["uri"] for post in result["posts"]]
        collected_uris = set(
            db.scalars(
                select(CollectedBlueskyPost.uri).where(
                    CollectedBlueskyPost.uri.in_(uris)
                )
            ).all()
        )

    posts: list[BlueskySearchPostResponse] = []
    for post in result["posts"]:
        sentiment_id, sentiment = sentiment_service.predict(post["text"])
        posts.append(
            BlueskySearchPostResponse(
                **post,
                sentiment=sentiment,
                sentiment_id=sentiment_id,
                collected=post["uri"] in collected_uris,
            )
        )

    return BlueskySearchResult(
        cursor=result["cursor"],
        posts=posts,
        has_more=result["has_more"],
        fetched_count=result["fetched_count"],
        error_message=result["error_message"],
    )


@app.post(
    "/api/bluesky/collect",
    response_model=BlueskyCollectionResponse,
)
def collect_bluesky_posts(
    search_request: BlueskySearchRequest,
    request: Request,
    db: Session | None = Depends(get_db),
) -> BlueskyCollectionResponse:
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

    run = BlueskyCollectionRun(
        query=search_request.query,
        status="running",
        searched_count=0,
        collected_count=0,
        duplicate_count=0,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    if search_request.posts is not None:
        result = {
            "cursor": search_request.cursor,
            "posts": [
                {
                    "uri": post.uri,
                    "cid": post.cid,
                    "text": post.text,
                    "author_hash": post.author_hash,
                    "post_created_at": post.post_created_at,
                    "like_count": post.like_count,
                    "repost_count": post.repost_count,
                    "reply_count": post.reply_count,
                    "language": post.language,
                    "source_platform": "bluesky",
                }
                for post in search_request.posts
            ],
        }
    else:
        try:
            result = BlueskyService().search(
                search_request.query,
                search_request.limit,
                search_request.cursor,
            )
        except BlueskyRateLimitError as exc:
            run.status = "failed"
            run.error_message = str(exc)
            run.finished_at = datetime.now(timezone.utc)
            db.commit()
            raise HTTPException(
                status_code=429,
                detail=str(exc),
                headers={"Retry-After": exc.retry_after} if exc.retry_after else None,
            ) from exc
        except BlueskyAPIError as exc:
            run.status = "failed"
            run.error_message = str(exc)
            run.finished_at = datetime.now(timezone.utc)
            db.commit()
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    collected_posts: list[CollectedBlueskyPost] = []
    duplicate_count = 0
    selected_uris = (
        set(search_request.uris)
        if search_request.uris is not None
        else None
    )
    for normalized in result["posts"]:
        if selected_uris is not None and normalized["uri"] not in selected_uris:
            continue
        existing = db.scalars(
            select(CollectedBlueskyPost)
            .where(CollectedBlueskyPost.uri == normalized["uri"])
            .limit(1)
        ).first()
        if existing is not None:
            duplicate_count += 1
            continue

        sentiment_id, sentiment = sentiment_service.predict(normalized["text"])
        post = CollectedBlueskyPost(
            uri=normalized["uri"],
            cid=normalized["cid"],
            text=normalized["text"],
            author_hash=normalized["author_hash"],
            post_created_at=normalized["post_created_at"],
            like_count=normalized["like_count"],
            repost_count=normalized["repost_count"],
            reply_count=normalized["reply_count"],
            language=normalized["language"],
            source_platform="bluesky",
            sentiment_label=sentiment,
            sentiment_id=sentiment_id,
            query=search_request.query,
        )
        try:
            with db.begin_nested():
                db.add(post)
                db.flush()
        except IntegrityError:
            duplicate_count += 1
            continue
        collected_posts.append(post)

    run.searched_count = len(result["posts"])
    run.collected_count = len(collected_posts)
    run.duplicate_count = duplicate_count
    run.cursor = result["cursor"]
    run.status = "completed"
    run.error_message = None
    run.finished_at = datetime.now(timezone.utc)
    try:
        db.commit()
        for post in collected_posts:
            db.refresh(post)
    except SQLAlchemyError as exc:
        db.rollback()
        run.status = "failed"
        run.error_message = "Could not persist collected Bluesky posts."
        run.finished_at = datetime.now(timezone.utc)
        db.commit()
        logger.exception("Could not persist collected Bluesky posts.")
        raise HTTPException(
            status_code=503,
            detail="Could not persist collected Bluesky posts.",
        ) from exc

    return BlueskyCollectionResponse(
        run_id=run.id,
        query=run.query,
        status=run.status,
        searched_count=run.searched_count,
        collected_count=run.collected_count,
        duplicate_count=run.duplicate_count,
        cursor=run.cursor,
        posts=[
            post
            for post in [
                CollectedBlueskyPostResponse(**_collected_post_response(item))
                for item in collected_posts
            ]
        ],
    )


@app.get(
    "/api/bluesky/posts",
    response_model=list[CollectedBlueskyPostResponse],
)
def get_collected_bluesky_posts(
    db: Session | None = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[CollectedBlueskyPostResponse]:
    if db is None:
        raise HTTPException(
            status_code=503,
            detail="PostgreSQL is not available. Check the API health status.",
        )
    try:
        posts = db.scalars(
            select(CollectedBlueskyPost)
            .order_by(
                CollectedBlueskyPost.collected_at.desc(),
                CollectedBlueskyPost.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        ).all()
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail="Collected Bluesky posts are unavailable.",
        ) from exc

    return [
        CollectedBlueskyPostResponse(**_collected_post_response(post))
        for post in posts
    ]


@app.get(
    "/api/bluesky/stats",
    response_model=BlueskyCollectionStatsResponse,
)
def get_bluesky_collection_stats(
    db: Session | None = Depends(get_db),
) -> BlueskyCollectionStatsResponse:
    if db is None:
        raise HTTPException(
            status_code=503,
            detail="PostgreSQL is not available. Check the API health status.",
        )
    try:
        sentiment_results = db.execute(
            select(
                CollectedBlueskyPost.sentiment_label,
                func.count(CollectedBlueskyPost.id),
            ).group_by(CollectedBlueskyPost.sentiment_label)
        ).all()
        run_count = db.scalar(
            select(func.count(BlueskyCollectionRun.id))
        ) or 0
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail="Bluesky collection statistics are unavailable.",
        ) from exc

    counts = {"negative": 0, "neutral": 0, "positive": 0}
    for label, count in sentiment_results:
        counts[label] = count
    return BlueskyCollectionStatsResponse(
        total_posts=sum(counts.values()),
        negative=counts["negative"],
        neutral=counts["neutral"],
        positive=counts["positive"],
        collection_runs=run_count,
    )


@app.get(
    "/api/bluesky/status",
    response_model=BlueskyCollectionStatusResponse,
)
def get_bluesky_collection_status(
    db: Session | None = Depends(get_db),
) -> BlueskyCollectionStatusResponse:
    if db is None:
        return BlueskyCollectionStatusResponse(
            run_id=None,
            query=None,
            status=None,
            searched_count=0,
            collected_count=0,
            duplicate_count=0,
            started_at=None,
            finished_at=None,
            error_message="PostgreSQL is not available.",
        )
    run = db.scalars(
        select(BlueskyCollectionRun)
        .order_by(
            BlueskyCollectionRun.started_at.desc(),
            BlueskyCollectionRun.id.desc(),
        )
        .limit(1)
    ).first()
    if run is None:
        return BlueskyCollectionStatusResponse(
            run_id=None,
            query=None,
            status=None,
            searched_count=0,
            collected_count=0,
            duplicate_count=0,
            started_at=None,
            finished_at=None,
            error_message=None,
        )
    return BlueskyCollectionStatusResponse(
        run_id=run.id,
        query=run.query,
        status=run.status,
        searched_count=run.searched_count,
        collected_count=run.collected_count,
        duplicate_count=run.duplicate_count,
        started_at=run.started_at,
        finished_at=run.finished_at,
        error_message=run.error_message,
    )
