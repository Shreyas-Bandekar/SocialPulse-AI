from datetime import datetime

from pydantic import BaseModel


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
    language: str | None = None
    source_platform: str = "bluesky"


class BlueskySearchResult(BaseModel):
    cursor: str | None
    posts: list[BlueskySearchPostResponse]
    has_more: bool = False
    fetched_count: int = 0
    error_message: str | None = None
