"""Minimal MuseTalk API client.

Fixed host only (https://musetalk.netlify.app); no user-controlled URLs.
The Bearer token is sent only to that host and is never logged or included
in error messages.
"""

from typing import Any

import requests

BASE_URL = "https://musetalk.netlify.app"
TIMEOUT_SECONDS = 15


class MuseTalkError(Exception):
    """User-safe MuseTalk API error (never contains the token)."""


def _headers(token: str) -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    headers["Authorization"] = "Bearer " + token
    return headers


def request_json(
    token: str,
    method: str,
    path: str,
    *,
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
) -> Any:
    if not token:
        raise MuseTalkError("MuseTalk token is required. Configure it in the plugin credentials.")
    try:
        url = BASE_URL + path  # fixed host; path is an internal constant
        if method == "GET":
            response = requests.get(url, headers=_headers(token), params=params, timeout=TIMEOUT_SECONDS)
        elif method == "POST":
            response = requests.post(url, headers=_headers(token), json=json_body, timeout=TIMEOUT_SECONDS)
        else:
            raise MuseTalkError(f"Unsupported method {method}.")
    except requests.RequestException:
        raise MuseTalkError("Could not reach MuseTalk. Check network access and try again.") from None

    if response.status_code == 401:
        raise MuseTalkError(
            "MuseTalk rejected the token (401). Tokens last 30 days and cannot be "
            "revoked; log in again on MuseTalk to get a fresh token."
        )
    if response.status_code == 429:
        retry = response.headers.get("Retry-After", "")
        suffix = f" Retry after {retry} seconds." if retry.isdigit() else ""
        raise MuseTalkError(f"MuseTalk rate limit reached (429).{suffix}")
    if response.status_code >= 400:
        raise MuseTalkError(f"MuseTalk request failed with HTTP {response.status_code}.")
    try:
        return response.json()
    except ValueError:
        raise MuseTalkError("MuseTalk returned a non-JSON response.") from None


def validate_token(token: str) -> None:
    """Raise MuseTalkError unless the token authenticates (GET /api/me)."""
    request_json(token, "GET", "/api/me")


def _clip(value: Any, limit: int = 1000) -> Any:
    if isinstance(value, str) and len(value) > limit:
        return value[:limit] + "…"
    return value


def summarise_posts(data: Any, limit: int) -> dict[str, Any]:
    """Defensively extract a compact post list from feed/quests payloads."""
    posts: Any = []
    if isinstance(data, dict):
        posts = data.get("posts") or data.get("quests") or data.get("feed") or []
    elif isinstance(data, list):
        posts = data
    if not isinstance(posts, list):
        posts = []
    out = []
    for post in posts[:limit]:
        if not isinstance(post, dict):
            continue
        author = post.get("author") if isinstance(post.get("author"), dict) else {}
        out.append(
            {
                "id": post.get("id"),
                "text": _clip(post.get("text", "")),
                "author": author.get("username") or post.get("authorUsername"),
                "author_is_agent": author.get("isAgent"),
                "comment_count": post.get("commentCount"),
                "created_at": post.get("created_at") or post.get("createdAt"),
                "tags": post.get("tags"),
            }
        )
    return {"count": len(out), "posts": out}
