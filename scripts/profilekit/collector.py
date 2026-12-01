"""Collect public GitHub metrics into a normalised, privacy-filtered document.

Privacy model (see docs/PRIVACY.md):
* Only PUBLIC repositories are listed; any node whose repository is private is dropped,
  whatever the token can see.
* Private work is represented solely by anonymous daily contribution counts, which GitHub
  already shows publicly when the owner enables "Include private contributions".
* Search queries always carry ``is:public``.
"""

from __future__ import annotations

import datetime as dt
import re
from collections import Counter
from typing import Dict, List

from .github_api import ApiError, GitHubClient, log
from .safety import safe_color, safe_int, safe_label, safe_repo_name, valid_login

SCHEMA_VERSION = 1

PROFILE_QUERY = """
query($login: String!) {
  user(login: $login) {
    login createdAt
    followers { totalCount }
    contributionsCollection { contributionYears }
    repositoriesContributedTo(first: 50, privacy: PUBLIC, includeUserRepositories: false,
      contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, PULL_REQUEST_REVIEW]) {
      totalCount nodes { nameWithOwner isPrivate }
    }
  }
}"""

REPOS_QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    repositories(first: 50, after: $cursor, privacy: PUBLIC, ownerAffiliations: OWNER, orderBy: {field: NAME, direction: ASC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        name isFork isPrivate stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } }
      }
    }
  }
}"""

CALENDAR_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
      commitContributionsByRepository(maxRepositories: 100) {
        repository { isPrivate }
        contributions(first: 100) { nodes { occurredAt commitCount } }
      }
    }
  }
}"""

# Paginated typed contributions; each node is checked for repository privacy.
TYPED_QUERIES = {
    "pull_requests": ("pullRequestContributions", "occurredAt pullRequest { merged repository { isPrivate } }"),
    "reviews": ("pullRequestReviewContributions", "occurredAt repository { isPrivate }"),
    "issues": ("issueContributions", "occurredAt issue { repository { isPrivate } }"),
}
TYPED_TEMPLATE = """
query($login: String!, $from: DateTime!, $to: DateTime!, $cursor: String) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      %s(first: 100, after: $cursor) { pageInfo { hasNextPage endCursor } nodes { %s } }
    }
  }
}"""

_ACHIEVEMENT = re.compile(
    r'<a href="/[A-Za-z0-9-]+\?achievement=([a-z0-9-]{1,40})&amp;tab=achievements"[^>]*>'
    r'\s*<img[^>]*alt="Achievement: ([^"]{1,48})"[^>]*>'
    r'(?:\s*<span[^>]*achievement-tier-label--(bronze|silver|gold)[^>]*>\s*x([2-9])\s*</span>)?'
)


_META = re.compile(r'<meta (?:property|name)="(og:image|twitter:description)" content="([^"]{1,300})"')
_DESCRIPTION = re.compile(r"^[A-Za-z0-9 ,.'()&/!?-]{3,140}$")
_TIER_IMAGE = re.compile(r"/assets/([a-z0-9-]+?)-(default|bronze|silver|gold)-[0-9a-f]+\.png$")


def parse_achievement_detail(html: str, login: str, slug: str) -> dict:
    """Official description and tier name from the public achievement page's social-card metadata."""
    meta = {k: v for k, v in _META.findall(html)}
    out = {}
    desc = meta.get("twitter:description", "").replace("&#39;", "'").replace("&amp;", "&")
    prefix = f"@{login} "
    if desc.startswith(prefix):
        desc = desc[len(prefix):]
        desc = desc[:1].upper() + desc[1:]
    if _DESCRIPTION.match(desc):
        out["description"] = desc
    image = _TIER_IMAGE.search(meta.get("og:image", ""))
    if image and image.group(1) == slug:
        out["tier_name"] = image.group(2)
    return out


def _user(data: dict) -> dict:
    user = data.get("user")
    if not isinstance(user, dict):
        raise ApiError("user not found or not visible")
    return user


def _is_public(repo: object) -> bool:
    return isinstance(repo, dict) and repo.get("isPrivate") is False


def _day(timestamp: str) -> str:
    return dt.datetime.fromisoformat(timestamp.replace("Z", "+00:00")).astimezone(dt.timezone.utc).date().isoformat()


def _year_range(year: int, as_of: dt.date) -> Dict[str, str]:
    end = min(dt.date(year, 12, 31), as_of)
    return {"from": f"{year}-01-01T00:00:00Z", "to": f"{end.isoformat()}T23:59:59Z"}


def parse_achievements(html: str) -> List[dict]:
    seen, items = set(), []
    for slug, name, color, tier in _ACHIEVEMENT.findall(html):
        label = safe_label(name)
        if slug in seen or label is None:
            continue
        seen.add(slug)
        items.append({"slug": slug, "name": label, "tier": int(tier) if tier else 1, "tier_color": color or "default"})
    return items


def collect(client: GitHubClient, login: str, as_of: dt.date, privacy: dict) -> dict:
    login = valid_login(login)
    log(f"collecting public metrics for {login} as of {as_of.isoformat()}")
    profile = _user(client.graphql(PROFILE_QUERY, {"login": login}))
    years = sorted(y for y in profile["contributionsCollection"]["contributionYears"] if isinstance(y, int) and y <= as_of.year)

    # Calendar + typed public contributions per year.
    calendar: Dict[str, int] = {}
    public_by_day: Dict[str, Counter] = {}

    def add(kind: str, day: str, amount: int = 1) -> None:
        if day <= as_of.isoformat():
            public_by_day.setdefault(day, Counter())[kind] += amount

    merged_by_day: Counter = Counter()
    for year in years:
        variables = dict(_year_range(year, as_of), login=login)
        coll = _user(client.graphql(CALENDAR_QUERY, variables))["contributionsCollection"]
        for week in coll["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                if d["date"] <= as_of.isoformat():
                    calendar[d["date"]] = safe_int(d["contributionCount"])
        for entry in coll["commitContributionsByRepository"]:
            if _is_public(entry.get("repository")):
                for node in entry["contributions"]["nodes"]:
                    add("commits", _day(node["occurredAt"]), safe_int(node["commitCount"]))
        for kind, (field, selection) in TYPED_QUERIES.items():
            query = TYPED_TEMPLATE % (field, selection)
            nodes = client.graphql_paginate(query, variables, lambda d, f=field: _user(d)["contributionsCollection"][f])
            for node in nodes:
                repo = node.get("repository") or (node.get("pullRequest") or {}).get("repository") or (node.get("issue") or {}).get("repository")
                if not _is_public(repo):
                    continue
                day = _day(node["occurredAt"])
                add(kind, day)
                if kind == "pull_requests" and node["pullRequest"].get("merged") and day <= as_of.isoformat():
                    merged_by_day[day] += 1
        log(f"year {year}: calendar and typed contributions collected")

    if not privacy.get("publish_restricted_contribution_counts", False):
        calendar = {day: sum(c.values()) for day, c in public_by_day.items() if day <= as_of.isoformat()}

    # Public repositories (owned). Private ones are excluded by query AND by node check.
    excluded = set(privacy.get("exclude_language_repositories", []))
    languages: Dict[str, dict] = {}
    stars, owned, sources = 0, 0, 0
    nodes = client.graphql_paginate(REPOS_QUERY, {"login": login}, lambda d: _user(d)["repositories"])
    for repo in nodes:
        if not _is_public(repo):
            continue
        owned += 1
        stars += safe_int(repo["stargazerCount"])
        if repo.get("isFork") or repo.get("name") in excluded:
            continue
        sources += 1
        for edge in repo["languages"]["edges"]:
            name = safe_label(edge["node"]["name"])
            if name:
                entry = languages.setdefault(name, {"name": name, "bytes": 0, "color": safe_color(edge["node"].get("color"), "#8B949E")})
                entry["bytes"] += safe_int(edge["size"])

    contributed = profile["repositoriesContributedTo"]
    oss = [n["nameWithOwner"] for n in contributed["nodes"] if _is_public(n) and safe_repo_name(n.get("nameWithOwner"))]

    totals = {
        "pull_requests_opened": client.search_total(f"author:{login} type:pr is:public"),
        "pull_requests_merged": client.search_total(f"author:{login} type:pr is:public is:merged"),
        "issues_opened": client.search_total(f"author:{login} type:issue is:public"),
        "pull_requests_reviewed": client.search_total(f"reviewed-by:{login} type:pr is:public -author:{login}"),
    }

    achievements = {"available": False, "items": []}
    if privacy.get("fetch_public_achievements", True):
        try:
            items = parse_achievements(client.fetch_public_html(f"https://github.com/{login}?tab=achievements"))
            for item in items:
                try:
                    page = client.fetch_public_html(
                        f"https://github.com/{login}?achievement={item['slug']}&tab=achievements")
                    item.update(parse_achievement_detail(page, login, item["slug"]))
                except ApiError as exc:
                    log(f"achievement detail unavailable for {item['slug']}: {exc}")
            achievements = {"available": bool(items), "items": items,
                            "url": f"https://github.com/{login}?tab=achievements"}
        except ApiError as exc:
            log(f"achievements unavailable: {exc}")

    first_day = min(calendar) if calendar else as_of.isoformat()
    start = dt.date.fromisoformat(first_day[:4] + "-01-01")
    span = (as_of - start).days + 1
    compact = [calendar.get((start + dt.timedelta(days=i)).isoformat(), 0) for i in range(span)]

    return {
        "schema": SCHEMA_VERSION,
        "login": login,
        "as_of": as_of.isoformat(),
        "account_created": _day(profile["createdAt"]),
        "contribution_years": years,
        "calendar": {"start": start.isoformat(), "counts": compact},
        "public_activity_by_day": {
            day: dict(sorted(dict(c, merged=merged_by_day.get(day, 0)).items()))
            for day, c in sorted(public_by_day.items())
        },
        "public_totals": dict(totals, followers=safe_int(profile["followers"]["totalCount"]),
                              public_repositories=owned, stars=stars,
                              open_source_repositories=safe_int(contributed["totalCount"])),
        "open_source_repositories": sorted(oss)[: int(privacy.get("max_listed_open_source_repositories", 6))],
        "languages": {
            "source_repositories": sources,
            "items": sorted(languages.values(), key=lambda x: (-x["bytes"], x["name"])),
        },
        "achievements": achievements,
        "privacy": {
            "restricted_counts_published": bool(privacy.get("publish_restricted_contribution_counts", False)),
        },
    }
