import hashlib
import logging
import os
from datetime import datetime
from typing import Any

import httpx


logger = logging.getLogger(__name__)

DEFAULT_BLUESKY_API_BASE_URL = "https://public.api.bsky.app"


class BlueskyAPIError(RuntimeError):
    pass


class BlueskyRateLimitError(BlueskyAPIError):
    def __init__(self, retry_after: str | None = None) -> None:
        self.retry_after = retry_after
        super().__init__(
            "Bluesky is rate limiting requests."
            + (f" Retry after {retry_after} seconds." if retry_after else "")
        )


class BlueskyService:
    def __init__(self, transport: httpx.BaseTransport | None = None) -> None:
        self.base_url = os.getenv(
            "BLUESKY_API_BASE_URL",
            DEFAULT_BLUESKY_API_BASE_URL,
        ).rstrip("/")
        try:
            self.timeout = float(
                os.getenv("BLUESKY_REQUEST_TIMEOUT_SECONDS", "15")
            )
        except ValueError:
            self.timeout = 15.0
        self.author_hash_salt = os.getenv("BLUESKY_AUTHOR_HASH_SALT", "")
        self._transport = transport

    def _client(self) -> httpx.Client:
        return httpx.Client(
            timeout=self.timeout,
            transport=self._transport,
            headers={"Accept": "application/json", "User-Agent": "SocialPulse-AI/1.0"},
        )

    @staticmethod
    def _clean_text(value: Any) -> str:
        if not isinstance(value, str):
            return ""
        return " ".join(value.split()).strip()

    @staticmethod
    def _parse_timestamp(value: Any) -> datetime | None:
        if not isinstance(value, str) or not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            logger.warning("Ignoring unrecognized Bluesky timestamp: %s", value)
            return None

    def _author_hash(self, author: dict[str, Any]) -> str:
        identifier = author.get("did") or author.get("handle") or "unknown"
        return hashlib.sha256(
            f"{self.author_hash_salt}:{identifier}".encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _safe_count(post: dict[str, Any], field: str) -> int:
        value = post.get(field)
        return value if isinstance(value, int) and value >= 0 else 0

    def normalize_post(self, post: dict[str, Any]) -> dict[str, Any] | None:
        uri = post.get("uri")
        record = post.get("record")
        if not isinstance(uri, str) or not uri:
            return None
        if not isinstance(record, dict):
            return None

        text = self._clean_text(record.get("text"))
        if not text:
            return None

        langs = record.get("langs")
        language = langs[0].strip() if isinstance(langs, list) and langs else None

        author = post.get("author")
        author = author if isinstance(author, dict) else {}

        return {
            "uri": uri,
            "cid": post.get("cid") if isinstance(post.get("cid"), str) else None,
            "text": text,
            "author_hash": self._author_hash(author),
            "post_created_at": self._parse_timestamp(record.get("createdAt")),
            "like_count": self._safe_count(post, "likeCount"),
            "repost_count": self._safe_count(post, "repostCount"),
            "reply_count": self._safe_count(post, "replyCount"),
            "language": language,
            "source_platform": "bluesky",
        }

    def search(
        self,
        query: str,
        limit: int = 25,
        cursor: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, str | int] = {"q": query, "limit": limit}
        if cursor:
            params["cursor"] = cursor

        try:
            with self._client() as client:
                response = client.get(
                    f"{self.base_url}/xrpc/app.bsky.feed.searchPosts",
                    params=params,
                )
        except httpx.TimeoutException as exc:
            raise BlueskyAPIError("Bluesky timed out while searching posts.") from exc
        except httpx.RequestError as exc:
            raise BlueskyAPIError(
                "Could not connect to the Bluesky API."
            ) from exc

        if response.status_code == 429:
            raise BlueskyRateLimitError(
                response.headers.get("Retry-After")
            )
        if response.status_code >= 400:
            raise BlueskyAPIError(
                f"Bluesky API returned HTTP {response.status_code}."
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise BlueskyAPIError(
                "Bluesky returned an invalid JSON response."
            ) from exc

        if not isinstance(payload, dict) or not isinstance(payload.get("posts"), list):
            raise BlueskyAPIError(
                "Bluesky returned an unexpected search response."
            )

        normalized_posts = []
        for post in payload["posts"]:
            if isinstance(post, dict):
                normalized = self.normalize_post(post)
                if normalized is not None:
                    normalized_posts.append(normalized)

        next_cursor = payload.get("cursor")
        return {
            "cursor": next_cursor if isinstance(next_cursor, str) else None,
            "posts": normalized_posts,
        }
