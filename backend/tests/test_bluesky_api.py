import pytest
from fastapi.testclient import TestClient

from app import main
from app.services.bluesky_service import (
    BlueskyAccessDeniedError,
    BlueskyAPIError,
    BlueskyCursorError,
    BlueskyRateLimitError,
)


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
                "text": "Flooding reported near the river.",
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


def test_search_returns_public_post_content_without_analysis(monkeypatch):
    class _Service:
        def search(self, query, limit, cursor):
            assert (query, limit, cursor) == ("flooding", 25, None)
            return _service_result()

    monkeypatch.setattr(main, "BlueskyService", _Service)

    response = TestClient(main.app).get("/api/bluesky/search?query=flooding")

    assert response.status_code == 200
    payload = response.json()
    assert payload["has_more"] is True
    assert payload["posts"][0]["text"] == "Flooding reported near the river."
    assert "sentiment" not in payload["posts"][0]
    assert "hazard" not in payload["posts"][0]


@pytest.mark.parametrize(
    ("error", "status_code", "retry_after"),
    [
        (BlueskyRateLimitError("20"), 429, "20"),
        (BlueskyAccessDeniedError("Bluesky denied access."), 403, None),
        (BlueskyCursorError("Cursor expired."), 400, None),
        (BlueskyAPIError("Bluesky is temporarily unavailable."), 502, None),
    ],
)
def test_search_maps_upstream_errors_to_http_responses(
    monkeypatch,
    error,
    status_code,
    retry_after,
):
    class _Service:
        def search(self, query, limit, cursor):
            raise error

    monkeypatch.setattr(main, "BlueskyService", _Service)

    response = TestClient(main.app).get("/api/bluesky/search?query=flooding")

    assert response.status_code == status_code
    assert response.json()["detail"]
    if retry_after:
        assert response.headers["retry-after"] == retry_after


def test_search_rejects_empty_incoming_cursor():
    response = TestClient(main.app).get(
        "/api/bluesky/search?query=flooding&cursor="
    )

    assert response.status_code == 422


def test_health_reports_analysis_as_unavailable():
    response = TestClient(main.app).get("/health")

    assert response.status_code == 200
    assert response.json()["environmental_analysis_available"] is False
