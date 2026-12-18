from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator


SentimentLabel = Literal["negative", "neutral", "positive"]


class SentimentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Text must not be empty or whitespace-only.")
        return value


class SentimentResponse(BaseModel):
    text: str
    sentiment: SentimentLabel
    sentiment_id: int
    prediction_id: int


class SentimentHistoryItem(BaseModel):
    prediction_id: int
    text: str
    sentiment: SentimentLabel
    sentiment_id: int
    created_at: datetime


class SentimentStatsResponse(BaseModel):
    total_predictions: int
    negative: int
    neutral: int
    positive: int


class BlueskyCollectPostRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    uri: str
    cid: str | None = None
    text: str
    author_hash: str
    post_created_at: datetime | None = None
    like_count: int = 0
    repost_count: int = 0
    reply_count: int = 0
    language: str | None = None

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Text must not be empty.")
        return value.strip()


class BlueskySearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str
    limit: int = 25
    cursor: str | None = None
    uris: list[str] | None = None
    posts: list[BlueskyCollectPostRequest] | None = None

    @field_validator("query")
    @classmethod
    def query_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Query must not be empty or whitespace-only.")
        if len(value.strip()) > 200:
            raise ValueError("Query must not exceed 200 characters.")
        return value.strip()


    @field_validator("limit")
    @classmethod
    def limit_must_be_valid(cls, value: int) -> int:
        if value < 1 or value > 100:
            raise ValueError("Limit must be between 1 and 100.")
        return value

    @field_validator("cursor")
    @classmethod
    def cursor_must_be_valid(cls, value: str | None) -> str | None:
        if value is not None and (not value or len(value) > 500):
            raise ValueError("Cursor must contain between 1 and 500 characters.")
        return value


class CollectedBlueskyPostResponse(BaseModel):
    post_id: int
    uri: str
    text: str
    author_hash: str
    post_created_at: datetime | None
    like_count: int
    repost_count: int
    reply_count: int
    language: str | None
    source_platform: str
    sentiment: SentimentLabel
    sentiment_id: int
    query: str
    collected_at: datetime


class BlueskySearchPostResponse(BaseModel):
    uri: str
    cid: str | None = None
    text: str
    author_hash: str
    author_handle: str | None = None
    author_display_name: str | None = None
    post_created_at: datetime | None
    like_count: int
    repost_count: int
    reply_count: int
    language: str | None
    source_platform: str = "bluesky"
    sentiment: SentimentLabel | None = None
    sentiment_id: int | None = None
    collected: bool = False


class BlueskySearchResult(BaseModel):
    cursor: str | None
    posts: list[BlueskySearchPostResponse]
    has_more: bool = False
    fetched_count: int = 0
    error_message: str | None = None


class BlueskyCollectionResponse(BaseModel):
    run_id: int
    query: str
    status: str
    searched_count: int
    collected_count: int
    duplicate_count: int
    cursor: str | None
    posts: list[CollectedBlueskyPostResponse]
    error_message: str | None = None


class BlueskyCollectionStatsResponse(BaseModel):
    total_posts: int
    negative: int
    neutral: int
    positive: int
    collection_runs: int


class BlueskyCollectionStatusResponse(BaseModel):
    run_id: int | None
    query: str | None
    status: str | None
    searched_count: int
    collected_count: int
    duplicate_count: int
    started_at: datetime | None
    finished_at: datetime | None
    error_message: str | None
