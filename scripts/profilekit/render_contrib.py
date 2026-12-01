"""Contribution intelligence panels: heatmap, calendar, isometric, snake, rolling, patterns, trends."""

from __future__ import annotations

import calendar as pycal
import datetime as dt
import math
from typing import List, Tuple

from . import analytics as an
from .components import PAD, W, Ctx, css, delta_text, frame, label, legend_scale, note, tile
from .model import MONTHS, compact, fmt_date, fmt_int
from .svg import document, el, g, line, num, path, polygon, rect, text, text_width

ONE = dt.timedelta(days=1)
TRAVEL = 0.9
REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def _grid_days(m: dict) -> List[Tuple[int, int, dt.date, int]]:
    """(week, weekday-row, date, count) for the last 53 Sunday-started weeks up to as_of."""
    as_of: dt.date = m["as_of"]
    end_sunday = as_of - dt.timedelta(days=(as_of.weekday() + 1) % 7)
    start = end_sunday - dt.timedelta(weeks=52)
    cal: an.Calendar = m["calendar"]
    out, day = [], start
    while day <= as_of:
        delta = (day - start).days
        out.append((delta // 7, delta % 7, day, cal.count(day)))
        day += ONE
    return out


def _month_labels(cells, x0: float, pitch: float, y: float) -> List[str]:
    """Label a column when its Sunday is the first Sunday of a month."""
    return [
        text(x0 + week * pitch, y, MONTHS[day.month - 1], class_="sb", font_size=11)
        for week, row, day, _ in cells
        if row == 0 and day.day <= 7 and week <= 51
    ]


# --- Heatmap ---------------------------------------------------------------------------------

def heatmap(m: dict, ctx: Ctx) -> str:
    cells = _grid_days(m)
    total = sum(c for *_, c in cells)
    th = m["thresholds"]
    h = 236
    x0, y0, cell, pitch = PAD + 34, 92, 12, 15
    parts = frame(ctx, h, "Contribution heatmap", f"53 weeks to {fmt_date(m['as_of'])} · UTC")
    parts += _month_labels(cells, x0, pitch, y0 - 10)
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        parts.append(text(PAD, y0 + row * pitch + 10, name, class_="sb", font_size=11))
    for week, row, day, count in cells:
        lvl = an.level(count, th)
        parts.append(rect(x0 + week * pitch, y0 + row * pitch, cell, cell, rx=2.5, fill=ctx.c["heat"][lvl]))
    parts.append(rect(x0 + cells[-1][0] * pitch - 1.5, y0 + cells[-1][1] * pitch - 1.5, cell + 3, cell + 3, rx=3.5,
                      stroke=ctx.c["accent"], stroke_width=1.2))
    parts.append(text(PAD, h - 22, f"{fmt_int(total)} contributions", class_="tx b", font_size=13))
    parts.append(note(h - 22, "· levels are quartiles of active days · outlined cell = today", PAD + 150))
    parts.append(legend_scale(ctx, W - PAD - 36, h - 33))
    desc = f"Daily contribution heatmap for the 53 weeks ending {m['as_of'].isoformat()}: {total} contributions."
    return document(W, h, "Contribution heatmap", desc, parts, css(ctx))


# --- Calendar --------------------------------------------------------------------------------

def year_calendar(m: dict, ctx: Ctx) -> str:
    as_of: dt.date = m["as_of"]
    year = as_of.year
    cal: an.Calendar = m["calendar"]
    th = m["thresholds"]
    cell, pitch = 13, 16
    block_w = 7 * pitch - 3
    gap_x = (W - 2 * PAD - 6 * block_w) / 5
    h = 418
    parts = frame(ctx, h, f"{year} calendar", f"Jan 1 – Dec 31 · {fmt_int(m['ytd']['current'])} contributions so far")
    for i in range(12):
        col, row = i % 6, i // 6
        bx = PAD + col * (block_w + gap_x)
        by = 84 + row * 166
        first = dt.date(year, i + 1, 1)
        days_in = pycal.monthrange(year, i + 1)[1]
        month_total = cal.total(first, min(dt.date(year, i + 1, days_in), as_of)) if first <= as_of else 0
        parts.append(text(bx, by, MONTHS[i], class_="tx b", font_size=13))
        parts.append(text(bx + block_w, by, compact(month_total) if first <= as_of else "", class_="mono mu",
                          font_size=11, text_anchor="end"))
        for d, letter in enumerate("MTWTFSS"):
            parts.append(text(bx + d * pitch + cell / 2, by + 20, letter, class_="sb", font_size=9.5, text_anchor="middle"))
        offset = first.weekday()
        for day_no in range(days_in):
            day = first + dt.timedelta(days=day_no)
            slot = offset + day_no
            x, y = bx + (slot % 7) * pitch, by + 28 + (slot // 7) * pitch
            if day > as_of:
                parts.append(rect(x + 0.5, y + 0.5, cell - 1, cell - 1, rx=2.5, stroke=ctx.c["border"], stroke_dasharray="2 2"))
                continue
            parts.append(rect(x, y, cell, cell, rx=2.5, fill=ctx.c["heat"][an.level(cal.count(day), th)]))
            if day == as_of:
                parts.append(rect(x - 1.5, y - 1.5, cell + 3, cell + 3, rx=3.5, stroke=ctx.c["accent"], stroke_width=1.4))
    parts.append(note(h - 22, "Dashed cells are future days · outlined cell is today · month totals top right"))
    parts.append(legend_scale(ctx, W - PAD - 36, h - 33))
    desc = f"Month-by-month contribution calendar for {year} up to {as_of.isoformat()}."
    return document(W, h, f"{year} contribution calendar", desc, parts, css(ctx))


# --- Isometric -------------------------------------------------------------------------------

def isometric(m: dict, ctx: Ctx) -> str:
    cells = _grid_days(m)
    th = m["thresholds"]
    peak = max([c for *_, c in cells] + [1])
    h = 420
    a, b = 8.6, 4.3          # 2:1 isometric half-diagonals
    ox, oy = PAD + 7 * a + 10, 130
    parts = frame(ctx, h, "Isometric contribution landscape", "53 weeks · height ∝ √ daily contributions")
    for week, row, day, count in sorted(cells, key=lambda t: (t[0] + t[1], t[0])):
        lvl = an.level(count, th)
        cx, cy = ox + (week - row) * a + 6 * a, oy + (week + row) * b
        hh = 1.0 if count == 0 else 3 + math.sqrt(count / peak) * 74
        k = 0.88
        top = [(cx, cy - b * k - hh), (cx + a * k, cy - hh), (cx, cy + b * k - hh), (cx - a * k, cy - hh)]
        left = [top[3], top[2], (top[2][0], top[2][1] + hh), (top[3][0], top[3][1] + hh)]
        right = [top[2], top[1], (top[1][0], top[1][1] + hh), (top[2][0], top[2][1] + hh)]
        parts.append(polygon(left, fill=ctx.c["iso_left"][lvl]))
        parts.append(polygon(right, fill=ctx.c["iso_right"][lvl]))
        parts.append(polygon(top, fill=ctx.c["heat"][lvl]))
    cons = an.consistency([(day, count) for _, _, day, count in cells])
    stats = [
        ("Contributions", fmt_int(sum(c for *_, c in cells))),
        ("Active days", f"{cons['active_days']} / {len(cells)}"),
        ("Active weeks", f"{cons['active_weeks']} / {cons['weeks']}"),
        ("Median / active day", num(cons["median_active"])),
    ]
    sx = W - PAD - 190
    parts.append(label(sx, 92, "Window summary"))
    for i, (k, v) in enumerate(stats):
        y = 128 + i * 58
        parts.append(text(sx, y, k, class_="mu", font_size=12.5))
        parts.append(text(sx, y + 26, v, class_="tx b", font_size=22))
    parts.append(note(h - 22, "Rendered from anonymous daily totals; bars are not scaled to time spent."))
    parts.append(legend_scale(ctx, W - PAD - 36, h - 33))
    desc = "Isometric 3D bar landscape of daily contributions over the last 53 weeks."
    return document(W, h, "Isometric contribution landscape", desc, parts, css(ctx))


# --- Snake -----------------------------------------------------------------------------------

def snake(m: dict, ctx: Ctx) -> str:
    cells = _grid_days(m)
    th = m["thresholds"]
    h = 222
    x0, y0, cell, pitch = PAD + 34, 76, 12, 15
    centre = lambda wk, rw: (x0 + wk * pitch + cell / 2, y0 + rw * pitch + cell / 2)  # noqa: E731
    active = [(wk, rw, c) for wk, rw, _, c in cells if c > 0]
    # Boustrophedon order through active cells, moving only horizontally/vertically.
    active.sort(key=lambda t: (t[0], t[1] if t[0] % 2 == 0 else -t[1]))
    sx, sy = x0 - 14, y0 + 7 * pitch + 2
    points = [(sx, sy)]
    for wk, rw, _ in active:
        tx, ty = centre(wk, rw)
        px, py = points[-1]
        if px != tx and py != ty:
            points.append((tx, py))
        points.append((tx, ty))
    ex = x0 + 53 * pitch + 4
    if points[-1][1] != sy:
        points.append((points[-1][0], sy))
    points.append((ex, sy))
    seg = [math.hypot(x2 - x1, y2 - y1) for (x1, y1), (x2, y2) in zip(points, points[1:])]
    length = sum(seg) or 1.0
    dur = round(min(max(length / 70.0 / TRAVEL, 10.0), 40.0), 1)
    d = "M" + " L".join(f"{num(x)} {num(y)}" for x, y in points)

    reach = {}
    acc = 0.0
    for (p1, p2), s in zip(zip(points, points[1:]), seg):
        acc += s
        reach.setdefault(p2, acc / length)

    parts = frame(ctx, h, "Contribution snake", f"{len(active)} active days · {num(dur)}s loop")
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        parts.append(text(PAD, y0 + row * pitch + 10, name, class_="sb", font_size=11))
    empty = ctx.c["heat"][0]
    for wk, rw, _, count in cells:
        x, y = x0 + wk * pitch, y0 + rw * pitch
        lvl = an.level(count, th)
        if lvl == 0:
            parts.append(rect(x, y, cell, cell, rx=2.5, fill=empty))
            continue
        t = min(max(reach.get(centre(wk, rw), 0.0) * TRAVEL, 0.001), TRAVEL)
        fill = ctx.c["heat"][lvl]
        anim = el("animate", None, attributeName="fill", values=f"{fill};{empty};{empty};{fill}",
                  keyTimes=f"0;{t:.4f};0.97;1", calcMode="discrete", dur=f"{num(dur)}s", repeatCount="indefinite")
        parts.append(el("rect", [anim], x=num(x), y=num(y), width=cell, height=cell, rx="2.5", fill=fill))
    body = []
    segments = 6
    lag = pitch / (length / (dur * TRAVEL))  # one cell pitch between segments
    for i in reversed(range(segments)):
        size = cell - i * 0.9
        tone = ctx.c["accent"] if i == 0 else ctx.c["accent_alt"]
        begin = f"{num(-(dur - i * lag) if i else 0)}s"
        # Travel for TRAVEL of the loop, then rest hidden so trailing segments never wrap visibly.
        motion = el("animateMotion", None, path=d, dur=f"{num(dur)}s", repeatCount="indefinite", begin=begin,
                    calcMode="linear", keyPoints="0;1;1", keyTimes=f"0;{TRAVEL};1")
        fade = el("animate", None, attributeName="fill-opacity", values="0;1;1;0;0",
                  keyTimes=f"0;0.02;{TRAVEL - 0.02:.2f};{TRAVEL};1", dur=f"{num(dur)}s", begin=begin,
                  repeatCount="indefinite")
        body.append(el("rect", [motion, fade], x=num(-size / 2), y=num(-size / 2), width=num(size), height=num(size),
                       rx=num(3.5 if i == 0 else 2.5), fill=tone, opacity=num(1 - i * 0.12)))
    parts.append(g(body))
    parts.append(note(h - 18, "Visits every active day of the last 53 weeks in week order; eaten cells reappear each loop."))
    desc = f"Animated snake traversing {len(active)} active contribution days of the last 53 weeks."
    return document(W, h, "Contribution snake", desc, parts, css(ctx))


# --- Rolling windows -------------------------------------------------------------------------

def _bars(ctx: Ctx, days, x: float, y: float, w: float, h: float, avg: int = 0) -> List[str]:
    peak = max([c for _, c in days] + [1])
    n = len(days)
    pitch = w / n
    bw = max(pitch - (2 if n <= 31 else 1), 1.5)
    parts = [line(x, y + h, x + w, y + h, stroke=ctx.c["border"])]
    for frac in (0.5, 1.0):
        parts.append(line(x, y + h - h * frac, x + w, y + h - h * frac, stroke=ctx.c["border"], stroke_dasharray="2 4"))
    parts.append(text(x + w, y - 6, f"max {peak}/day", class_="mono sb", font_size=10, text_anchor="end"))
    for i, (_, c) in enumerate(days):
        bh = (c / peak) * h
        if c:
            parts.append(rect(x + i * pitch, y + h - max(bh, 2), bw, max(bh, 2), rx=min(bw / 2, 2), fill=ctx.c["accent"]))
    if avg and n > avg:
        pts = []
        for i in range(n):
            chunk = [c for _, c in days[max(0, i - avg + 1):i + 1]]
            pts.append((x + i * pitch + bw / 2, y + h - (sum(chunk) / len(chunk)) / peak * h))
        parts.append(path("M" + " L".join(f"{num(px)} {num(py)}" for px, py in pts), stroke=ctx.c["accent_alt"],
                          stroke_width=1.8, stroke_linejoin="round", fill="none"))
    first, last = days[0][0], days[-1][0]
    parts.append(text(x, y + h + 16, fmt_date(first, False), class_="sb", font_size=11))
    parts.append(text(x + w, y + h + 16, fmt_date(last, False), class_="sb", font_size=11, text_anchor="end"))
    return parts


def rolling(m: dict, ctx: Ctx) -> str:
    h = 312
    parts = frame(ctx, h, "Rolling activity", f"Windows end {fmt_date(m['as_of'])} · compared with the preceding window")
    col_w = (W - 2 * PAD - 32) / 2
    for i, (key, gkey, title, avg) in enumerate((("last30", "growth30", "Last 30 days", 0), ("last90", "growth90", "Last 90 days", 7))):
        x = PAD + i * (col_w + 32)
        days = m[key]
        total = sum(c for _, c in days)
        active = sum(1 for _, c in days if c)
        parts.append(label(x, 82, title))
        parts.append(text(x, 116, fmt_int(total), class_="tx b", font_size=28))
        parts.append(text(x + 10 + text_width(fmt_int(total), 28, 600), 116, f"contributions · {active} active days", class_="mu", font_size=12.5))
        dtxt, tone = delta_text(m[gkey])
        parts.append(text(x, 138, dtxt, class_=tone, font_size=12))
        parts += _bars(ctx, days, x, 162, col_w, 96, avg)
    parts.append(note(h - 10, "Bars: daily totals · purple line: 7-day moving average · change % suppressed when the baseline is under 30."))
    desc = f"Daily contributions for the last 30 and 90 days ending {m['as_of'].isoformat()}."
    return document(W, h, "Rolling 30 and 90 day activity", desc, parts, css(ctx))


# --- Patterns --------------------------------------------------------------------------------

def patterns(m: dict, ctx: Ctx) -> str:
    h = 300
    parts = frame(ctx, h, "Activity patterns", "Last 12 months · UTC")
    months = m["monthly"]
    peak = max([t for _, t in months] + [1])
    lx, lw, top, ch = PAD, 500, 96, 140
    parts.append(label(lx, 82, "Monthly distribution"))
    pitch = lw / 12
    parts.append(line(lx, top + ch, lx + lw, top + ch, stroke=ctx.c["border"]))
    for i, (key, total) in enumerate(months):
        bh = total / peak * ch
        x = lx + i * pitch
        parts.append(rect(x + 6, top + ch - max(bh, 2 if total else 0), pitch - 12, max(bh, 2 if total else 0), rx=3,
                          fill=ctx.c["accent"] if i == 11 else ctx.c["heat"][3]))
        parts.append(text(x + pitch / 2, top + ch - bh - 6, compact(total), class_="mono mu", font_size=10, text_anchor="middle"))
        mname = MONTHS[int(key[5:]) - 1]
        parts.append(text(x + pitch / 2, top + ch + 17, mname, class_="sb", font_size=11, text_anchor="middle"))
        if key.endswith("-01") or i == 0:
            parts.append(text(x + pitch / 2, top + ch + 32, key[:4], class_="mono sb", font_size=9.5, text_anchor="middle"))
    rx = PAD + lw + 40
    rw = W - PAD - rx
    week = m["weekday"]
    total = sum(week) or 1
    parts.append(label(rx, 82, "Day of week · 365 days"))
    for i, name in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
        y = 100 + i * 23
        share = week[i] / total
        parts.append(text(rx, y + 10, name, class_="mu", font_size=11.5))
        parts.append(rect(rx + 36, y, rw - 90, 12, rx=6, fill=ctx.c["heat"][0]))
        if week[i]:
            parts.append(rect(rx + 36, y, max((rw - 90) * share / (max(week) / total), 4), 12, rx=6, fill=ctx.c["accent_alt"]))
        parts.append(text(W - PAD, y + 10, f"{share * 100:.0f}%", class_="mono tx", font_size=11, text_anchor="end"))
    parts.append(note(h - 16, "Current month is partial (highlighted). Shares are of all contributions in the last 365 days."))
    desc = "Monthly contribution distribution for 12 months and share of contributions per weekday."
    return document(W, h, "Activity patterns", desc, parts, css(ctx))


# --- Trends ----------------------------------------------------------------------------------

def trends(m: dict, ctx: Ctx) -> str:
    h = 330
    parts = frame(ctx, h, "Trends, streaks and consistency", f"As of {fmt_date(m['as_of'])}")
    years = m["years"]
    peak = max([t for _, t in years] + [1])
    lx, lw, top, ch = PAD, 330, 100, 150
    parts.append(label(lx, 82, "Contributions by year"))
    pitch = lw / max(len(years), 1)
    parts.append(line(lx, top + ch, lx + lw, top + ch, stroke=ctx.c["border"]))
    for i, (year, total) in enumerate(years):
        bh = math.sqrt(total / peak) * ch if total else 0
        x = lx + i * pitch
        current = year == m["as_of"].year
        parts.append(rect(x + 8, top + ch - max(bh, 2 if total else 0), pitch - 16, max(bh, 2 if total else 0), rx=3,
                          fill=ctx.c["accent"] if current else ctx.c["heat"][2]))
        parts.append(text(x + pitch / 2, top + ch - bh - 7, compact(total), class_="mono tx", font_size=10.5, text_anchor="middle"))
        parts.append(text(x + pitch / 2, top + ch + 17, f"{year}{' YTD' if current else ''}", class_="sb", font_size=10.5, text_anchor="middle"))
    parts.append(text(lx, top + ch + 40, "Bar height uses a square-root scale so small years stay visible.", class_="sb", font_size=10.5))

    s, c, ytd = m["streaks"], m["consistency"], m["ytd"]
    yg = an.growth(ytd["current"], ytd["previous_same_period"])
    dtxt, tone = delta_text(yg)
    rx = lx + lw + 28
    tw, th, gap = (W - PAD - rx - 2 * 12) / 3, 100, 12
    longest = "—"
    if s["longest_start"]:
        a, b = dt.date.fromisoformat(s["longest_start"]), dt.date.fromisoformat(s["longest_end"])
        longest = f"{fmt_date(a, False)} – {fmt_date(b)}" if a.year == b.year else f"{fmt_date(a)} – {fmt_date(b)}"
    current_sub = "no activity yesterday or today" if not s["current"] else f"since {fmt_date(dt.date.fromisoformat(s['current_start']), False)}"
    tiles = [
        ("Current streak", f"{s['current']} d", current_sub, ""),
        ("Longest streak", f"{s['longest']} d", longest, ""),
        (f"{ytd['year']} year to date", fmt_int(ytd["current"]), f"same period {ytd['year'] - 1}: {fmt_int(ytd['previous_same_period'])}", ""),
        ("Active days · 365d", f"{c['active_days']}", f"{c['active_ratio']}% of {c['days']} days", ""),
        ("Active weeks · 52w", f"{c['active_weeks']} / {c['weeks']}", "weeks with any activity", ""),
        ("Median per active day", num(c["median_active"]), "contributions · 365d", ""),
    ]
    for i, (t, v, sub, scope) in enumerate(tiles):
        x = rx + (i % 3) * (tw + gap)
        y = 72 + (i // 3) * (th + gap)
        parts.append(tile(ctx, x, y, tw, th, t, v, sub, scope, value_size=24))
    parts.append(text(rx, h - 34, dtxt.replace("previous", "same period last year", 1), class_=tone, font_size=12))
    parts.append(note(h - 14, "Streaks count consecutive UTC days with at least one contribution; an empty today does not break the current streak."))
    desc = (f"Yearly contribution totals, current streak {s['current']} days, longest streak {s['longest']} days, "
            f"{c['active_days']} active days in the last 365.")
    return document(W, h, "Trends, streaks and consistency", desc, parts, css(ctx))
