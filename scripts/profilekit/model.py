"""Derive every rendered number from metrics.json in one place."""

from __future__ import annotations

import datetime as dt
from collections import Counter
from typing import Dict, List, Optional

from . import analytics as an

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
KINDS = [("commits", "Commits"), ("pull_requests", "Pull requests"), ("reviews", "Code reviews"), ("issues", "Issues")]


def fmt_int(n: int) -> str:
    return f"{n:,}"


def fmt_date(day: dt.date, year: bool = True) -> str:
    return f"{MONTHS[day.month - 1]} {day.day}, {day.year}" if year else f"{MONTHS[day.month - 1]} {day.day}"


def compact(n: int) -> str:
    if n >= 10000:
        return f"{n / 1000:.1f}k".replace(".0k", "k")
    return fmt_int(n)


def _milestone(values: List[int], current: int, label: str, unit: str) -> dict:
    reached = [v for v in values if current >= v]
    upcoming = [v for v in values if current < v]
    nxt: Optional[int] = upcoming[0] if upcoming else None
    base = reached[-1] if reached else 0
    progress = 1.0 if nxt is None else (current - base) / float(nxt - base)
    return {"label": label, "unit": unit, "current": current, "reached": reached[-1] if reached else None,
            "next": nxt, "progress": round(max(0.0, min(progress, 1.0)), 3)}


def build(metrics: dict, profile: dict) -> dict:
    as_of = dt.date.fromisoformat(metrics["as_of"])
    cal = an.Calendar.from_compact(metrics["calendar"]["start"], metrics["calendar"]["counts"])
    first_year = int(metrics["calendar"]["start"][:4])
    years = an.year_totals(cal, as_of, first_year)
    last365 = an.window(cal, as_of, 365)
    total365 = sum(c for _, c in last365)
    lifetime = sum(t for _, t in years)
    streak = an.streaks(cal, as_of)

    activity: Dict[str, dict] = metrics.get("public_activity_by_day", {})
    start365 = (as_of - dt.timedelta(days=364)).isoformat()
    breakdown = Counter()
    month_keys = [m for m, _ in an.monthly_totals(cal, as_of, 12)]
    by_month = {k: {m: 0 for m in month_keys} for k, _ in KINDS}
    for day, kinds in activity.items():
        for kind, _ in KINDS:
            n = int(kinds.get(kind, 0))
            if start365 <= day <= as_of.isoformat():
                breakdown[kind] += n
            if day[:7] in by_month[kind]:
                by_month[kind][day[:7]] += n
    public_365 = sum(breakdown[k] for k, _ in KINDS)

    ms_cfg = profile.get("milestones", {})
    pt = metrics["public_totals"]
    active_years = sum(1 for _, t in years if t > 0)
    milestones = [
        _milestone(ms_cfg.get("lifetime_contributions", []), lifetime, "Lifetime contributions", "contributions"),
        _milestone(ms_cfg.get("rolling_year_contributions", []), total365, "Rolling 365 days", "contributions"),
        _milestone(ms_cfg.get("longest_streak_days", []), streak["longest"], "Longest streak", "days"),
        _milestone(ms_cfg.get("active_years", []), active_years, "Active years", "years"),
        _milestone(ms_cfg.get("public_merged_pull_requests", []), pt["pull_requests_merged"], "Public merged PRs", "pull requests"),
    ]

    return {
        "as_of": as_of,
        "login": metrics["login"],
        "profile": profile,
        "calendar": cal,
        "first_year": first_year,
        "years": years,
        "lifetime": lifetime,
        "ytd": an.ytd_comparison(cal, as_of),
        "last365": last365,
        "total365": total365,
        "last30": an.window(cal, as_of, 30),
        "last90": an.window(cal, as_of, 90),
        "growth30": an.rolling_growth(cal, as_of, 30),
        "growth90": an.rolling_growth(cal, as_of, 90),
        "streaks": streak,
        "weekday": an.weekday_distribution(last365),
        "monthly": an.monthly_totals(cal, as_of, 12),
        "consistency": an.consistency(last365),
        "thresholds": an.level_thresholds([c for _, c in last365]),
        "public_totals": pt,
        "breakdown": {**{k: breakdown[k] for k, _ in KINDS}, "undisclosed": max(0, total365 - public_365)},
        "public_by_month": by_month,
        "languages": metrics["languages"],
        "open_source": metrics.get("open_source_repositories", []),
        "achievements": metrics["achievements"],
        "milestones": milestones,
        "active_years": active_years,
        "restricted_published": metrics.get("privacy", {}).get("restricted_counts_published", False),
    }
