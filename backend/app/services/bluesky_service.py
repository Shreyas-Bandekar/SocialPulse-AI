import hashlib
import logging
import os
import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import httpx


logger = logging.getLogger(__name__)

DEFAULT_BLUESKY_API_BASE_URL = "https://public.api.bsky.app"
FALLBACK_BLUESKY_API_BASE_URL = "https://api.bsky.app"
MAX_RETRIES = 2
MAX_RETRY_DELAY_SECONDS = 2.0
MAX_RETRY_AFTER_SECONDS = 30.0
RETRY_JITTER_SECONDS = 0.1


class BlueskyAPIError(RuntimeError):
    pass


class BlueskyRateLimitError(BlueskyAPIError):
    def __init__(self, retry_after: str | None = None) -> None:
        self.retry_after = retry_after
        super().__init__(
            "Bluesky is rate limiting requests."
            + (f" Retry after {retry_after}." if retry_after else "")
        )


class BlueskyAccessDeniedError(BlueskyAPIError):
    pass


class BlueskyCursorError(BlueskyAPIError):
    pass


class BlueskyService:
    def __init__(self, transport: httpx.BaseTransport | None = None) -> None:
        configured_base_url = os.getenv(
            "BLUESKY_API_BASE_URL",
            DEFAULT_BLUESKY_API_BASE_URL,
        ).rstrip("/")
        candidate_urls = [configured_base_url]
        for fallback_url in (
            FALLBACK_BLUESKY_API_BASE_URL,
            DEFAULT_BLUESKY_API_BASE_URL,
        ):
            if fallback_url not in candidate_urls:
                candidate_urls.append(fallback_url)
        self.base_urls = candidate_urls
        self.base_url = candidate_urls[0]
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
    def _retry_after_seconds(value: str | None) -> float | None:
        if not value:
            return None
        try:
            return max(0.0, float(value))
        except ValueError:
            try:
                retry_at = parsedate_to_datetime(value)
            except (TypeError, ValueError, OverflowError):
                return None
            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(tzinfo=timezone.utc)
            return max(
                0.0,
                (retry_at - datetime.now(timezone.utc)).total_seconds(),
            )

    @staticmethod
    def _response_detail(response: httpx.Response) -> str:
        try:
            payload = response.json()
        except ValueError:
            payload = None
        if isinstance(payload, dict):
            detail = payload.get("message") or payload.get("error")
            if isinstance(detail, str) and detail.strip():
                return detail.strip()[:200]
        text = response.text.strip()
        if text.startswith("<"):
            return ""
        return text[:200] if text else ""

    @staticmethod
    def _is_rate_limit_response(response: httpx.Response) -> bool:
        detail = BlueskyService._response_detail(response).casefold()
        return any(
            marker in detail
            for marker in ("rate limit", "ratelimit", "too many requests")
        )

    @staticmethod
    def _is_permanent_access_denial(response: httpx.Response) -> bool:
        detail = BlueskyService._response_detail(response).casefold()
        return any(
            marker in detail
            for marker in (
                "access denied",
                "accessdenied",
                "unauthorized",
                "authentication required",
                "authenticationrequired",
                "forbidden",
            )
        )

    @staticmethod
    def _wait_before_retry(
        retry_number: int,
        retry_after: str | None = None,
    ) -> bool:
        server_delay = BlueskyService._retry_after_seconds(retry_after)
        if server_delay is not None:
            if server_delay > MAX_RETRY_AFTER_SECONDS:
                return False
            delay = server_delay + random.uniform(0, RETRY_JITTER_SECONDS)
        else:
            delay = min(
                MAX_RETRY_DELAY_SECONDS,
                0.25 * (2**retry_number),
            ) + random.uniform(0, RETRY_JITTER_SECONDS)
        time.sleep(delay)
        return True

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
        language = (
            langs[0].strip()
            if isinstance(langs, list)
            and langs
            and isinstance(langs[0], str)
            else None
        )

        author = post.get("author")
        author = author if isinstance(author, dict) else {}

        return {
            "uri": uri,
            "cid": post.get("cid") if isinstance(post.get("cid"), str) else None,
            "text": text,
            "author_hash": self._author_hash(author),
            "author_handle": author.get("handle") if isinstance(author.get("handle"), str) else None,
            "author_display_name": author.get("displayName") if isinstance(author.get("displayName"), str) else None,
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
        if cursor is not None and (not cursor or len(cursor) > 500):
            raise BlueskyCursorError(
                "The Bluesky cursor is missing or invalid. Refresh the feed to restart pagination."
            )

        params: dict[str, str | int] = {"q": query, "limit": limit}
        if cursor is not None:
            params["cursor"] = cursor

        response: httpx.Response | None = None
        for base_index, base_url in enumerate(self.base_urls):
            retry_number = 0 if base_index == 0 else MAX_RETRIES
            while True:
                try:
                    with self._client() as client:
                        response = client.get(
                            f"{base_url}/xrpc/app.bsky.feed.searchPosts",
                            params=params,
                        )
                except httpx.TimeoutException as exc:
                    if retry_number < MAX_RETRIES:
                        self._wait_before_retry(retry_number)
                        retry_number += 1
                        continue
                    if base_index < len(self.base_urls) - 1:
                        response = None
                        break
                    raise BlueskyAPIError(
                        "Bluesky timed out while searching posts."
                    ) from exc
                except httpx.RequestError as exc:
                    if retry_number < MAX_RETRIES:
                        self._wait_before_retry(retry_number)
                        retry_number += 1
                        continue
                    if base_index < len(self.base_urls) - 1:
                        response = None
                        break
                    raise BlueskyAPIError(
                        "Could not connect to the Bluesky API."
                    ) from exc

                status_code = response.status_code
                is_rate_limited = status_code == 429 or (
                    status_code == 403
                    and self._is_rate_limit_response(response)
                )
                if is_rate_limited:
                    retry_after = response.headers.get("Retry-After")
                    if retry_number < MAX_RETRIES and self._wait_before_retry(
                        retry_number,
                        retry_after,
                    ):
                        retry_number += 1
                        continue
                    raise BlueskyRateLimitError(retry_after)

                if status_code == 403:
                    detail = self._response_detail(response)
                    if self._is_permanent_access_denial(response):
                        raise BlueskyAccessDeniedError(
                            "Bluesky denied access to public search."
                            + (f" {detail}" if detail else "")
                        )
                    if base_url != self.base_urls[-1]:
                        break
                    raise BlueskyAccessDeniedError(
                        "Bluesky denied access to public search (HTTP 403)."
                        + (f" {detail}" if detail else "")
                    )

                if status_code in (400, 404, 410) and cursor is not None:
                    detail = self._response_detail(response)
                    raise BlueskyCursorError(
                        "Bluesky rejected or expired the pagination cursor. "
                        "Refresh the feed to restart pagination."
                        + (f" {detail}" if detail else "")
                    )

                if status_code in (500, 502, 503, 504):
                    if retry_number < MAX_RETRIES:
                        self._wait_before_retry(retry_number)
                        retry_number += 1
                        continue
                    if base_index < len(self.base_urls) - 1:
                        response = None
                        break
                    raise BlueskyAPIError(
                        f"Bluesky is temporarily unavailable (HTTP {status_code})."
                    )

                if (
                    status_code == 404
                    and cursor is None
                    and base_index < len(self.base_urls) - 1
                ):
                    break
                if status_code >= 400:
                    detail = self._response_detail(response)
                    raise BlueskyAPIError(
                        f"Bluesky API returned HTTP {status_code}."
                        + (f" {detail}" if detail else "")
                    )
                break

            if response is not None and 200 <= response.status_code < 300:
                break

        try:
            if response is None or not 200 <= response.status_code < 300:
                raise BlueskyAPIError(
                    "Bluesky API is unavailable or rejected the public search."
                )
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
            if not isinstance(post, dict):
                raise BlueskyAPIError(
                    "Bluesky returned an unexpected post in its search response."
                )
            normalized = self.normalize_post(post)
            if normalized is not None:
                normalized_posts.append(normalized)

        next_cursor = payload.get("cursor")
        if next_cursor is not None and (
            not isinstance(next_cursor, str) or not next_cursor
        ):
            raise BlueskyAPIError(
                "Bluesky returned an invalid pagination cursor."
            )
        return {
            "cursor": next_cursor,
            "posts": normalized_posts,
            "has_more": next_cursor is not None,
            "fetched_count": len(normalized_posts),
            "error_message": None,
        }
