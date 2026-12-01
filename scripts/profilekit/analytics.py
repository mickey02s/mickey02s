"""Pure contribution analytics over an anonymous daily-count calendar.

All windows are inclusive and end on ``as_of`` (a UTC calendar date).
"""

from __future__ import annotations

import datetime as dt
from statistics import median
from typing import Dict, List, Optional, Tuple

Day = Tuple[dt.date, int]
ONE = dt.timedelta(days=1)


class Calendar:
    def __init__(self, counts: Dict[dt.date, int]):
        self._counts = {d: int(c) for d, c in counts.items() if c}
        self.first = min(counts) if counts else None

    @classmethod
    def from_compact(cls, start: str, values: List[int]) -> "Calendar":
        origin = dt.date.fromisoformat(start)
        return cls({origin + dt.timedelta(days=i): v for i, v in enumerate(values)})

    def count(self, day: dt.date) -> int:
        return self._counts.get(day, 0)

    def days(self, start: dt.date, end: dt.date) -> List[Day]:
        out, day = [], start
        while day <= end:
            out.append((day, self.count(day)))
            day += ONE
        return out

    def total(self, start: dt.date, end: dt.date) -> int:
        return sum(c for d, c in self._counts.items() if start <= d <= end)

    def active_dates(self) -> List[dt.date]:
        return sorted(self._counts)


def window(cal: Calendar, as_of: dt.date, length: int) -> List[Day]:
    return cal.days(as_of - dt.timedelta(days=length - 1), as_of)


def same_day_previous_year(day: dt.date) -> dt.date:
    try:
        return day.replace(year=day.year - 1)
    except ValueError:  # 29 February -> 28 February
        return day.replace(year=day.year - 1, day=28)


def year_totals(cal: Calendar, as_of: dt.date, first_year: int) -> List[Tuple[int, int]]:
    return [
        (y, cal.total(dt.date(y, 1, 1), min(dt.date(y, 12, 31), as_of)))
        for y in range(first_year, as_of.year + 1)
    ]


def ytd_comparison(cal: Calendar, as_of: dt.date) -> dict:
    prev_end = same_day_previous_year(as_of)
    return {
        "year": as_of.year,
        "current": cal.total(dt.date(as_of.year, 1, 1), as_of),
        "previous_same_period": cal.total(dt.date(as_of.year - 1, 1, 1), prev_end),
        "previous_full_year": cal.total(dt.date(as_of.year - 1, 1, 1), dt.date(as_of.year - 1, 12, 31)),
        "previous_period_end": prev_end.isoformat(),
    }


def growth(current: int, previous: int, min_baseline: int = 30) -> dict:
    """Percentage change, suppressed when the baseline is too small to be meaningful."""
    pct: Optional[float] = None
    if previous >= min_baseline:
        pct = round((current - previous) * 100.0 / previous, 1)
    return {"current": current, "previous": previous, "delta": current - previous, "pct": pct}


def rolling_growth(cal: Calendar, as_of: dt.date, length: int) -> dict:
    cur = sum(c for _, c in window(cal, as_of, length))
    prev = sum(c for _, c in window(cal, as_of - dt.timedelta(days=length), length))
    return growth(cur, prev)


def streaks(cal: Calendar, as_of: dt.date) -> dict:
    """Current streak tolerates an empty ``as_of`` day (the day may still be in progress)."""
    cursor = as_of if cal.count(as_of) else as_of - ONE
    current_end = cursor if cal.count(cursor) else None
    current = 0
    while cal.count(cursor):
        current += 1
        cursor -= ONE
    best_len, best_start, best_end = 0, None, None
    run_len, run_start, prev = 0, None, None
    for day in cal.active_dates():
        if day > as_of:
            break
        if prev is not None and day - prev == ONE:
            run_len += 1
        else:
            run_len, run_start = 1, day
        if run_len > best_len:
            best_len, best_start, best_end = run_len, run_start, day
        prev = day
    return {
        "current": current,
        "current_start": (current_end - dt.timedelta(days=current - 1)).isoformat() if current else None,
        "longest": best_len,
        "longest_start": best_start.isoformat() if best_start else None,
        "longest_end": best_end.isoformat() if best_end else None,
    }


def weekday_distribution(days: List[Day]) -> List[int]:
    totals = [0] * 7
    for day, count in days:
        totals[day.weekday()] += count
    return totals


def monthly_totals(cal: Calendar, as_of: dt.date, months: int = 12) -> List[Tuple[str, int]]:
    out = []
    year, month = as_of.year, as_of.month
    for _ in range(months):
        start = dt.date(year, month, 1)
        end = (dt.date(year + (month == 12), month % 12 + 1, 1) - ONE)
        out.append((f"{year:04d}-{month:02d}", cal.total(start, min(end, as_of))))
        year, month = (year - 1, 12) if month == 1 else (year, month - 1)
    return list(reversed(out))


def consistency(days: List[Day]) -> dict:
    active = [c for _, c in days if c > 0]
    weeks = [days[i - 7:i] for i in range(len(days), 6, -7)]  # full 7-day blocks only
    return {
        "days": len(days),
        "active_days": len(active),
        "active_ratio": round(len(active) * 100.0 / len(days), 1) if days else 0.0,
        "weeks": len(weeks),
        "active_weeks": sum(1 for w in weeks if any(c for _, c in w)),
        "median_active": float(median(active)) if active else 0.0,
    }


def level_thresholds(counts: List[int]) -> List[int]:
    """Quartile thresholds over non-zero counts, mirroring GitHub's five-level scale."""
    values = sorted(c for c in counts if c > 0)
    if not values:
        return [1, 2, 3]
    q = [values[min(len(values) - 1, int(len(values) * p))] for p in (0.25, 0.5, 0.75)]
    for i in range(1, 3):
        q[i] = max(q[i], q[i - 1] + 1)
    return q


def level(count: int, thresholds: List[int]) -> int:
    if count <= 0:
        return 0
    for i, t in enumerate(thresholds):
        if count <= t:
            return i + 1
    return 4
