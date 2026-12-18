import pytest
from fastapi.testclient import TestClient

from app import main
from app.services.bluesky_service import (
    BlueskyAccessDeniedError,
    BlueskyAPIError,
    BlueskyCursorError,
    BlueskyRateLimitError,
)


class _LoadedSentimentService:
    is_loaded = True

    @staticmethod
    def predict(_text: str) -> tuple[int, str]:
        return 2, "positive"


def _service_result() -> dict:
    return {
        "cursor": "next-cursor",
        "has_more": True,
        "fetched_count": 1,
        "error_message": None,
        "posts": [
            {
                "uri": "at://did:plc:test/app.bsky.feed.post/1",
                "cid": "bafy-cid",
                "text": "A complete Bluesky post",
                "author_hash": "author-hash",
                "author_handle": "test.bsky.social",
                "author_display_name": "Test",
                "post_created_at": None,
                "like_count": 1,
                "repost_count": 2,
                "reply_count": 3,
                "language": "en",
                "source_platform": "bluesky",
            }
        ],
    }


def test_feed_returns_posts_and_pagination_metadata(monkeypatch):
    class _Service:
        def search(self, query, limit, cursor):
            assert (query, limit, cursor) == ("python", 25, None)
            return _service_result()

    monkeypatch.setattr(main, "BlueskyService", _Service)
    monkeypatch.setattr(
        main.app.state,
        "sentiment_service",
        _LoadedSentimentService(),
        raising=False,
    )

    response = TestClient(main.app).get("/api/bluesky/feed?query=python")

    assert response.status_code == 200
    payload = response.json()
    assert payload["cursor"] == "next-cursor"
    assert payload["has_more"] is True
    assert payload["fetched_count"] == 1
    assert payload["error_message"] is None
    assert payload["posts"][0]["text"] == "A complete Bluesky post"
    assert payload["posts"][0]["sentiment"] == "positive"


@pytest.mark.parametrize(
    ("error", "status_code", "retry_after"),
    [
        (BlueskyRateLimitError("20"), 429, "20"),
        (BlueskyAccessDeniedError("Bluesky denied access."), 403, None),
        (BlueskyCursorError("Cursor expired."), 400, None),
        (BlueskyAPIError("Bluesky is temporarily unavailable."), 502, None),
    ],
)
def test_feed_maps_upstream_errors_to_useful_http_responses(
    monkeypatch,
    error,
    status_code,
    retry_after,
):
    class _Service:
        def search(self, query, limit, cursor):
            raise error

    monkeypatch.setattr(main, "BlueskyService", _Service)
    monkeypatch.setattr(
        main.app.state,
        "sentiment_service",
        _LoadedSentimentService(),
        raising=False,
    )

    response = TestClient(main.app).get("/api/bluesky/feed?query=python")

    assert response.status_code == status_code
    assert response.json()["detail"]
    if retry_after:
        assert response.headers["retry-after"] == retry_after


def test_feed_rejects_empty_incoming_cursor():
    response = TestClient(main.app).get(
        "/api/bluesky/feed?query=python&cursor="
    )

    assert response.status_code == 422
