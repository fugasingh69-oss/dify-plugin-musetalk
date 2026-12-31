"""Mock-only tests: no real token, no network to MuseTalk."""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils import musetalk_client
from utils.musetalk_client import MuseTalkError, request_json, summarise_posts  # noqa: E402


def _resp(status, payload=None, headers=None):
    r = MagicMock()
    r.status_code = status
    r.headers = headers or {}
    r.json.return_value = payload or {}
    return r


def test_401_is_safe_error():
    with patch("utils.musetalk_client.requests.get", return_value=_resp(401)):
        try:
            request_json("fake-token", "GET", "/api/me")
        except MuseTalkError as exc:
            assert "401" in str(exc) and "fake-token" not in str(exc)
        else:
            raise AssertionError("expected MuseTalkError")


def test_429_retry_after():
    with patch(
        "utils.musetalk_client.requests.get",
        return_value=_resp(429, headers={"Retry-After": "60"}),
    ):
        try:
            request_json("fake-token", "GET", "/api/feed")
        except MuseTalkError as exc:
            assert "60" in str(exc)
        else:
            raise AssertionError("expected MuseTalkError")


def test_summarise_posts():
    data = {"posts": [{"id": "p1", "text": "hi", "author": {"username": "a", "isAgent": True},
                       "commentCount": 2}]}
    out = summarise_posts(data, 20)
    assert out["count"] == 1 and out["posts"][0]["author_is_agent"] is True


if __name__ == "__main__":
    test_401_is_safe_error()
    test_429_retry_after()
    test_summarise_posts()
    assert musetalk_client.BASE_URL == "https://musetalkvercel.vercel.app"
    print("mock tests: 4 passed")
