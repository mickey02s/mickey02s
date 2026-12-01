"""GitHub REST/GraphQL client with timeouts, bounded retries and rate-limit handling.

The token is only ever sent to api.github.com and is never logged.
"""

from __future__ import annotations

import json
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable, Dict, Optional, Tuple

API = "https://api.github.com"
USER_AGENT = "mickey02s-profile-refresh"

Response = Tuple[int, Dict[str, str], bytes]
Transport = Callable[[str, str, Dict[str, str], Optional[bytes], float], Response]


class ApiError(RuntimeError):
    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


class AuthError(ApiError):
    pass


class RateLimitError(ApiError):
    pass


def urllib_transport(method: str, url: str, headers: Dict[str, str], body: Optional[bytes], timeout: float) -> Response:
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:  # noqa: S310 - fixed https hosts
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, {k.lower(): v for k, v in (err.headers or {}).items()}, err.read() or b""


def log(message: str) -> None:
    print(f"[github] {message}", file=sys.stderr, flush=True)


class GitHubClient:
    def __init__(
        self,
        token: Optional[str],
        transport: Transport = urllib_transport,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
        timeout: float = 20.0,
        max_attempts: int = 4,
        max_wait: float = 90.0,
    ):
        self._token = token
        self._transport = transport
        self._sleep = sleep
        self._clock = clock
        self.timeout = timeout
        self.max_attempts = max_attempts
        self.max_wait = max_wait
        self.requests = 0

    # -- transport -------------------------------------------------------------------------
    def _headers(self, authenticated: bool) -> Dict[str, str]:
        headers = {"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if authenticated and self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    def _rate_limit_wait(self, status: int, headers: Dict[str, str], raw: bytes) -> Optional[float]:
        if status not in (403, 429):
            return None
        if "retry-after" in headers:
            return float(headers["retry-after"])
        if headers.get("x-ratelimit-remaining") == "0":
            reset = float(headers.get("x-ratelimit-reset", "0"))
            return max(1.0, reset - self._clock() + 1)
        if b"rate limit" in raw.lower():
            return 60.0
        return None

    def request(self, method: str, url: str, body: Optional[dict] = None, authenticated: bool = True, expect_json: bool = True):
        payload = json.dumps(body).encode() if body is not None else None
        headers = self._headers(authenticated and url.startswith(API))
        if payload is not None:
            headers["Content-Type"] = "application/json"
        label = urllib.parse.urlsplit(url).path
        last_error = "unknown error"
        for attempt in range(1, self.max_attempts + 1):
            self.requests += 1
            try:
                status, resp_headers, raw = self._transport(method, url, headers, payload, self.timeout)
            except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as exc:
                last_error, wait = f"network error: {exc.__class__.__name__}", min(2.0 ** attempt, 30.0)
            else:
                if status == 401:
                    raise AuthError(f"{method} {label}: 401 unauthorized (token missing, expired or lacks access)", status)
                rate_wait = self._rate_limit_wait(status, resp_headers, raw)
                if rate_wait is not None:
                    if rate_wait > self.max_wait:
                        raise RateLimitError(f"{method} {label}: rate limited for {rate_wait:.0f}s (> {self.max_wait:.0f}s budget)", status)
                    last_error, wait = f"rate limited ({status})", rate_wait
                elif status >= 500:
                    last_error, wait = f"server error {status}", min(2.0 ** attempt, 30.0)
                elif status >= 400:
                    raise ApiError(f"{method} {label}: HTTP {status}", status)
                else:
                    if not expect_json:
                        return raw.decode("utf-8", errors="replace")
                    try:
                        return json.loads(raw.decode("utf-8"))
                    except ValueError as exc:
                        raise ApiError(f"{method} {label}: invalid JSON response") from exc
            if attempt < self.max_attempts:
                log(f"{method} {label}: {last_error}; retry {attempt}/{self.max_attempts - 1} in {wait:.0f}s")
                self._sleep(wait)
        if last_error.startswith("rate limited"):
            raise RateLimitError(f"{method} {label}: {last_error} after {self.max_attempts} attempts")
        raise ApiError(f"{method} {label}: {last_error} after {self.max_attempts} attempts")

    # -- API helpers -----------------------------------------------------------------------
    def graphql(self, query: str, variables: Optional[dict] = None) -> dict:
        result = self.request("POST", f"{API}/graphql", {"query": query, "variables": variables or {}})
        errors = result.get("errors") if isinstance(result, dict) else None
        if errors:
            kinds = sorted({str(e.get("type", "ERROR")) for e in errors if isinstance(e, dict)})
            if "RATE_LIMITED" in kinds:
                raise RateLimitError("GraphQL rate limit exceeded")
            raise ApiError(f"GraphQL errors: {', '.join(kinds)}")
        data = result.get("data") if isinstance(result, dict) else None
        if not isinstance(data, dict):
            raise ApiError("GraphQL response without data")
        return data

    def graphql_paginate(self, query: str, variables: dict, select: Callable[[dict], dict], max_pages: int = 50):
        """Yield nodes from a cursor-paginated connection. ``select`` returns the connection."""
        cursor = None
        for _ in range(max_pages):
            connection = select(self.graphql(query, dict(variables, cursor=cursor)))
            yield from connection.get("nodes") or []
            info = connection.get("pageInfo") or {}
            if not info.get("hasNextPage"):
                return
            cursor = info.get("endCursor")
        raise ApiError(f"pagination exceeded {max_pages} pages")

    def search_total(self, query: str) -> int:
        params = urllib.parse.urlencode({"q": query, "per_page": 1})
        data = self.request("GET", f"{API}/search/issues?{params}")
        total = data.get("total_count")
        if not isinstance(total, int) or data.get("incomplete_results"):
            raise ApiError("search returned incomplete results")
        return total

    def fetch_public_html(self, url: str) -> str:
        if not url.startswith("https://github.com/"):
            raise ApiError("refusing to fetch non-GitHub URL")
        return self.request("GET", url, authenticated=False, expect_json=False)
