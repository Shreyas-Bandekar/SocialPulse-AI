import httpx
import pytest

from app.services.bluesky_service import (
    BlueskyAccessDeniedError,
    BlueskyAPIError,
    BlueskyCursorError,
    BlueskyRateLimitError,
    BlueskyService,
)


def _post(uri: str = "at://did:plc:test/app.bsky.feed.post/1") -> dict:
    return {
        "uri": uri,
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


def _success(posts: list[dict] | None = None, cursor: str | None = None):
    return httpx.Response(
        200,
        json={
            "cursor": cursor,
            "posts": posts or [],
        },
    )


def test_search_normalizes_first_page_and_reports_pagination_metadata():
    def mock_response(request):
        assert request.url.params["q"] == "hello"
        assert request.url.params["limit"] == "25"
        assert "cursor" not in request.url.params
        return _success([_post()], "next-page")

    service = BlueskyService(transport=httpx.MockTransport(mock_response))
    result = service.search("hello", 25)

    assert result["cursor"] == "next-page"
    assert result["has_more"] is True
    assert result["fetched_count"] == 1
    assert result["error_message"] is None
    assert result["posts"][0]["text"] == "Hello Bluesky"
    assert result["posts"][0]["language"] == "en"
    assert len(result["posts"][0]["author_hash"]) == 64


def test_search_passes_continuation_cursor_without_modification():
    cursor = "opaque+/= token"

    def mock_response(request):
        assert request.url.params["cursor"] == cursor
        return _success([_post()], "next-page")

    result = BlueskyService(
        transport=httpx.MockTransport(mock_response)
    ).search("hello", 25, cursor)

    assert result["cursor"] == "next-page"
    assert result["fetched_count"] == 1


def test_search_rejects_missing_or_oversized_continuation_cursor():
    service = BlueskyService(
        transport=httpx.MockTransport(lambda request: _success())
    )

    with pytest.raises(BlueskyCursorError):
        service.search("hello", 25, "")
    with pytest.raises(BlueskyCursorError):
        service.search("hello", 25, "x" * 501)


def test_search_handles_empty_page_without_a_next_cursor():
    result = BlueskyService(
        transport=httpx.MockTransport(lambda request: _success())
    ).search("nothingmatches", 25)

    assert result["posts"] == []
    assert result["cursor"] is None
    assert result["has_more"] is False
    assert result["fetched_count"] == 0


def test_search_handles_retry_after_on_rate_limit(monkeypatch):
    calls = 0
    delays = []

    def mock_response(request):
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(429, headers={"Retry-After": "3"})
        return _success()

    monkeypatch.setattr(
        "app.services.bluesky_service.time.sleep",
        delays.append,
    )
    monkeypatch.setattr(
        "app.services.bluesky_service.random.uniform",
        lambda _minimum, _maximum: 0,
    )

    result = BlueskyService(
        transport=httpx.MockTransport(mock_response)
    ).search("hello", 25)

    assert result["posts"] == []
    assert calls == 2
    assert delays == [3.0]


def test_search_stops_after_bounded_rate_limit_retries(monkeypatch):
    calls = 0

    def mock_response(request):
        nonlocal calls
        calls += 1
        return httpx.Response(429, json={"error": "RateLimitExceeded"})

    monkeypatch.setattr(
        "app.services.bluesky_service.time.sleep",
        lambda _delay: None,
    )
    monkeypatch.setattr(
        "app.services.bluesky_service.random.uniform",
        lambda _minimum, _maximum: 0,
    )

    with pytest.raises(BlueskyRateLimitError):
        BlueskyService(
            transport=httpx.MockTransport(mock_response)
        ).search("hello", 25)

    assert calls == 3


def test_search_does_not_treat_every_403_as_a_rate_limit():
    calls = 0

    def mock_response(request):
        nonlocal calls
        calls += 1
        return httpx.Response(403, json={"error": "Unauthorized"})

    with pytest.raises(BlueskyAccessDeniedError, match="denied access"):
        BlueskyService(
            transport=httpx.MockTransport(mock_response)
        ).search("hello", 25)

    assert calls == 1


def test_search_does_not_expose_html_from_an_access_denial():
    service = BlueskyService(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                403,
                text="<html><title>Forbidden</title></html>",
            )
        )
    )

    with pytest.raises(BlueskyAccessDeniedError) as error:
        service.search("hello", 25)

    assert "<html>" not in str(error.value)


def test_search_falls_back_to_another_host_after_unspecified_403(monkeypatch):
    monkeypatch.setenv(
        "BLUESKY_API_BASE_URL",
        "https://public.api.bsky.app",
    )

    def mock_response(request):
        if "public.api.bsky.app" in str(request.url):
            return httpx.Response(403, text="blocked")
        return _success([_post()], None)

    result = BlueskyService(
        transport=httpx.MockTransport(mock_response)
    ).search("python", 25)

    assert result["posts"][0]["text"] == "Hello Bluesky"
    assert result["has_more"] is False


def test_search_ignores_malformed_language_metadata():
    malformed_language_post = _post()
    malformed_language_post["record"]["langs"] = [123]

    result = BlueskyService(
        transport=httpx.MockTransport(
            lambda request: _success([malformed_language_post])
        )
    ).search("hello", 25)

    assert result["posts"][0]["language"] is None


def test_search_retries_temporary_server_failures_a_bounded_number_of_times(
    monkeypatch,
):
    calls = 0

    def mock_response(request):
        nonlocal calls
        calls += 1
        return httpx.Response(500, json={"error": "temporary"})

    monkeypatch.setattr(
        "app.services.bluesky_service.time.sleep",
        lambda _delay: None,
    )
    monkeypatch.setattr(
        "app.services.bluesky_service.random.uniform",
        lambda _minimum, _maximum: 0,
    )

    with pytest.raises(BlueskyAPIError, match="temporarily unavailable"):
        BlueskyService(
            transport=httpx.MockTransport(mock_response)
        ).search("hello", 25)

    assert calls == 4


def test_search_retries_network_timeouts_and_then_reports_them(monkeypatch):
    calls = 0

    def mock_response(request):
        nonlocal calls
        calls += 1
        raise httpx.ReadTimeout("upstream timed out", request=request)

    monkeypatch.setattr(
        "app.services.bluesky_service.time.sleep",
        lambda _delay: None,
    )
    monkeypatch.setattr(
        "app.services.bluesky_service.random.uniform",
        lambda _minimum, _maximum: 0,
    )

    with pytest.raises(BlueskyAPIError, match="timed out"):
        BlueskyService(
            transport=httpx.MockTransport(mock_response)
        ).search("hello", 25)

    assert calls == 4


def test_search_fails_over_after_bounded_server_retries(monkeypatch):
    monkeypatch.setenv(
        "BLUESKY_API_BASE_URL",
        "https://public.api.bsky.app",
    )
    primary_calls = 0
    fallback_calls = 0

    def mock_response(request):
        nonlocal primary_calls, fallback_calls
        if "public.api.bsky.app" in str(request.url):
            primary_calls += 1
            return httpx.Response(503)
        fallback_calls += 1
        return _success([_post()])

    monkeypatch.setattr(
        "app.services.bluesky_service.time.sleep",
        lambda _delay: None,
    )
    monkeypatch.setattr(
        "app.services.bluesky_service.random.uniform",
        lambda _minimum, _maximum: 0,
    )

    result = BlueskyService(
        transport=httpx.MockTransport(mock_response)
    ).search("hello", 25)

    assert result["posts"][0]["text"] == "Hello Bluesky"
    assert primary_calls == 3
    assert fallback_calls == 1


def test_search_rejects_an_expired_cursor():
    service = BlueskyService(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                400,
                json={"error": "InvalidCursor"},
            )
        )
    )

    with pytest.raises(BlueskyCursorError, match="rejected or expired"):
        service.search("hello", 25, "expired-cursor")


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, content="not-json"),
        httpx.Response(200, json={"posts": "not-a-list"}),
        httpx.Response(200, json={"posts": [], "cursor": 123}),
        httpx.Response(200, json={"posts": [123]}),
    ],
)
def test_search_rejects_malformed_upstream_responses(response):
    with pytest.raises(BlueskyAPIError):
        BlueskyService(
            transport=httpx.MockTransport(lambda request: response)
        ).search("hello", 25)
