import httpx

from app.services.bluesky_service import (
    BlueskyAPIError,
    BlueskyRateLimitError,
    BlueskyService,
)


def test_search_normalizes_public_post():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            json={
                "cursor": "next-page",
                "posts": [
                    {
                        "uri": "at://did:plc:test/app.bsky.feed.post/1",
                        "cid": "bafycid",
                        "record": {
                            "text": "  Hello   Bluesky  ",
                            "langs": ["en"],
                            "createdAt": "2026-12-17T12:00:00Z",
                        },
                        "author": {
                            "did": "did:plc:test",
                            "handle": "test.bsky.social",
                        },
                        "likeCount": 3,
                        "repostCount": 2,
                        "replyCount": 1,
                    }
                ],
            },
        )
    )

    result = BlueskyService(transport=transport).search("hello", 25)

    assert result["cursor"] == "next-page"
    assert result["posts"][0]["text"] == "Hello Bluesky"
    assert result["posts"][0]["language"] == "en"
    assert len(result["posts"][0]["author_hash"]) == 64


def test_search_handles_empty_result():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={"posts": []})
    )

    result = BlueskyService(transport=transport).search("nothingmatches", 25)

    assert result["posts"] == []
    assert result["cursor"] is None


def test_search_handles_rate_limit():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            429,
            headers={"Retry-After": "30"},
            json={"error": "RateLimitExceeded"},
        )
    )

    try:
        BlueskyService(transport=transport).search("hello", 25)
        assert False, "Expected BlueskyRateLimitError"
    except BlueskyRateLimitError as exc:
        assert exc.retry_after == "30"


def test_search_rejects_unexpected_response():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={"unexpected": True})
    )

    try:
        BlueskyService(transport=transport).search("hello", 25)
        assert False, "Expected BlueskyAPIError"
    except BlueskyAPIError:
        pass


def test_search_falls_back_when_configured_host_returns_403(monkeypatch):
    monkeypatch.setenv(
        "BLUESKY_API_BASE_URL",
        "https://public.api.bsky.app",
    )

    def mock_response(request):
        if "public.api.bsky.app" in str(request.url):
            return httpx.Response(403, text="blocked")
        return httpx.Response(
            200,
            json={
                "cursor": None,
                "posts": [
                    {
                        "uri": "at://did:plc:test/app.bsky.feed.post/2",
                        "record": {"text": "Python and Bluesky"},
                        "author": {"did": "did:plc:test"},
                        "likeCount": 1,
                        "repostCount": 0,
                        "replyCount": 0,
                    }
                ],
            },
        )

    result = BlueskyService(
        transport=httpx.MockTransport(mock_response)
    ).search("python", 25)

    assert result["posts"][0]["text"] == "Python and Bluesky"
