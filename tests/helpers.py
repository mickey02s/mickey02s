"""Synthetic fixtures. Nothing here is real account data; logins and repositories are invented."""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

FIXTURES = ROOT / "tests" / "fixtures"
CONFIG = ROOT / "config"


def load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def synthetic_metrics(as_of: str = "2024-03-01", start: str = "2022-01-01") -> dict:
    """Deterministic pseudo-random calendar with a few public contributions."""
    first = dt.date.fromisoformat(start)
    end = dt.date.fromisoformat(as_of)
    counts, seed = [], 7
    for i in range((end - first).days + 1):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        counts.append(0 if seed % 3 == 0 else seed % 9)
    return {
        "schema": 1,
        "login": "octo-fixture",
        "as_of": as_of,
        "account_created": start,
        "contribution_years": list(range(first.year, end.year + 1)),
        "calendar": {"start": start, "counts": counts},
        "public_activity_by_day": {
            "2024-01-10": {"commits": 3, "merged": 1, "pull_requests": 1},
            "2024-02-02": {"merged": 0, "reviews": 2, "issues": 1},
        },
        "public_totals": {
            "followers": 5, "issues_opened": 1, "open_source_repositories": 2, "public_repositories": 3,
            "pull_requests_merged": 12, "pull_requests_opened": 14, "pull_requests_reviewed": 4, "stars": 9,
        },
        "open_source_repositories": ["example-org/example-lib"],
        "languages": {"source_repositories": 2, "items": [
            {"name": "Python", "bytes": 3000, "color": "#3572A5"},
            {"name": "Shell", "bytes": 1000, "color": "#89E051"},
        ]},
        "achievements": {"available": True, "items": [
            {"slug": "pull-shark", "name": "Pull Shark", "tier": 2, "tier_color": "bronze", "tier_name": "bronze", "description": "Opened pull requests that have been merged."},
            {"slug": "yolo", "name": "YOLO", "tier": 1, "tier_color": "default"},
        ]},
        "privacy": {"restricted_counts_published": True},
    }


class FakeTransport:
    """Replays queued (status, headers, body) responses and records requests."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, method, url, headers, body, timeout):
        self.calls.append({"method": method, "url": url, "headers": dict(headers),
                           "body": json.loads(body) if body else None, "timeout": timeout})
        item = self.responses.pop(0)
        if isinstance(item, BaseException):
            raise item
        status, hdrs, payload = item
        raw = payload if isinstance(payload, (bytes, str)) else json.dumps(payload)
        return status, hdrs, raw.encode() if isinstance(raw, str) else raw


class FakeClient:
    """Answers collector queries from the graphql fixture, keyed by query shape."""

    def __init__(self, fixture: dict, achievements_html: str = "", fail_achievements: bool = False):
        self.fx = fixture
        self.html = achievements_html
        self.fail_achievements = fail_achievements
        self.queries = []

    def graphql(self, query, variables=None):
        self.queries.append((query, variables))
        if "contributionYears" in query:
            return self.fx["profile"]
        if "contributionCalendar" in query:
            return self.fx["calendar"][variables["from"][:4]]
        if "repositories(" in query:
            return self.fx["repos"][variables.get("cursor") or "first"]
        for field in ("pullRequestContributions", "pullRequestReviewContributions", "issueContributions"):
            if field in query:
                return self.fx["typed"][field][variables["from"][:4]][variables.get("cursor") or "first"]
        raise AssertionError("unexpected query")

    def graphql_paginate(self, query, variables, select, max_pages=50):
        from profilekit.github_api import GitHubClient
        return GitHubClient.graphql_paginate(self, query, variables, select, max_pages)

    def search_total(self, query):
        self.queries.append((query, None))
        assert "is:public" in query
        return self.fx["search"][query.split(" ")[0].split(":")[0] + ("+merged" if "is:merged" in query else "")
                                 + ("+issue" if "type:issue" in query else "")]

    def fetch_public_html(self, url):
        from profilekit.github_api import ApiError
        if self.fail_achievements:
            raise ApiError("HTTP 503", 503)
        if "achievement=" in url:
            raise ApiError("HTTP 404", 404)  # detail pages unavailable: items keep their basic fields
        return self.html
