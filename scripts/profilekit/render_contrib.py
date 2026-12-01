"""Contribution panels: calendar heatmap, snake, year calendar, isometric, rolling, patterns, trends.

Every function renders for ctx.layout (narrow 320 / medium 560 / wide 880 canvas units).
"""

from __future__ import annotations

import calendar as pycal
import datetime as dt
import math
from typing import List, Tuple

from . import analytics as an
from .components import (T_BODY, T_LABEL, T_LEAD, T_SMALL, T_VALUE, Ctx, delta_text, finish, grid, head, label,
                         legend_scale, note, tile)
from .model import MONTHS, compact, fmt_date, fmt_int
from .svg import el, g, line, num, path, polygon, rect, text, text_width

ONE = dt.timedelta(days=1)
TRAVEL = 0.9  # share of the snake loop spent moving; the rest is a hidden pause
REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _grid_days(m: dict) -> List[Tuple[int, int, dt.date, int]]:
    """(week, weekday-row Sun=0, date, count) for the last 53 Sunday-started weeks up to as_of."""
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


def _grid_geometry(ctx: Ctx, y0: float):
    """Blocks of weeks: wide/medium one row of 53 weeks, narrow two rows (27 + 26)."""
    label_w = 36
    blocks = [(0, 53)] if not ctx.narrow else [(0, 27), (27, 53)]
    per = max(b - a for a, b in blocks)
    pitch = (ctx.inner - label_w) / per
    cell = pitch * 0.8
    block_h = 7 * pitch + 30
    geo = [{"first": a, "last": b, "x0": ctx.P + label_w, "y0": y0 + 26 + i * (block_h + 12)}
           for i, (a, b) in enumerate(blocks)]
    return geo, pitch, cell, y0 + len(blocks) * (block_h + 12) - 12


def _place(geo, week: int):
    for blk in geo:
        if blk["first"] <= week < blk["last"]:
            return blk
    return geo[-1]


def _grid_labels(ctx: Ctx, geo, pitch: float, cells) -> List[str]:
    parts = []
    for blk in geo:
        for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
            parts.append(text(ctx.P, blk["y0"] + row * pitch + pitch * 0.62, name, class_="sb", font_size=T_LABEL))
        last_x = -99.0
        for week, row, day, _ in cells:
            if row == 0 and day.day <= 7 and blk["first"] <= week < blk["last"] - 1:
                x = blk["x0"] + (week - blk["first"]) * pitch
                if x - last_x > 34:
                    parts.append(text(x, blk["y0"] - 9, MONTHS[day.month - 1], class_="sb", font_size=T_LABEL))
                    last_x = x
    return parts


# --- Heatmap and snake -----------------------------------------------------------------------

def heatmap(m: dict, ctx: Ctx, snake_mode: bool = False) -> str:
    cells = _grid_days(m)
    th = m["thresholds"]
    total = sum(c for *_, c in cells)
    title = "Contribution snake" if snake_mode else "Contribution calendar"
    meta = f"53 weeks to {fmt_date(m['as_of'])} · UTC · public + anonymous private"
    parts, y = head(ctx, title, meta)
    geo, pitch, cell, y_end = _grid_geometry(ctx, y)
    parts += _grid_labels(ctx, geo, pitch, cells)
    centre, extra_css = {}, ""
    for week, row, day, count in cells:
        blk = _place(geo, week)
        x, yy = blk["x0"] + (week - blk["first"]) * pitch, blk["y0"] + row * pitch
        centre[(week, row)] = (x + cell / 2, yy + cell / 2)
        lvl = an.level(count, th)
        cls = f"c{week}-{row}" if snake_mode and lvl else None
        parts.append(rect(x, yy, cell, cell, rx=cell * 0.22, fill=ctx.c["heat"][lvl], class_=cls))
    if snake_mode:
        snake_parts, extra_css = _snake(ctx, cells, centre, geo, pitch, cell)
        parts += snake_parts
    else:
        cx, cy = centre[(cells[-1][0], cells[-1][1])]
        parts.append(rect(cx - cell / 2 - 2, cy - cell / 2 - 2, cell + 4, cell + 4, rx=cell * 0.3,
                          stroke=ctx.c["accent"], stroke_width=1.5))
    y = y_end + 30
    total_txt = f"{fmt_int(total)} contributions"
    parts.append(text(ctx.P, y, total_txt, class_="tx b", font_size=T_LEAD))
    if snake_mode:
        n_active = sum(1 for *_, c in cells if c)
        nt, y = note(ctx, y + 24, f"The snake visits all {n_active} active days in week order. "
                                  "It stays still when the viewer prefers reduced motion.")
        parts.append(nt)
    else:
        lg, lw = legend_scale(ctx, 0, 0, th)
        if ctx.P + text_width(total_txt, T_LEAD, 600) + 28 + lw <= ctx.W - ctx.P:
            parts.append(g([lg], transform=f"translate({num(ctx.W - ctx.P - lw)} {num(y)})"))
        else:
            y += 30
            parts.append(g([lg], transform=f"translate({num(ctx.P)} {num(y)})"))
        nt, y = note(ctx, y + 26, "Levels are quartiles of active days; numbers give each level's daily range. "
                                  "The outlined cell is today. Snapshot from the daily refresh, so GitHub's live "
                                  "graph may be slightly ahead.")
        parts.append(nt)
    desc = (f"{'Animated snake over the' if snake_mode else 'Daily'} contribution calendar for the 53 weeks ending "
            f"{m['as_of'].isoformat()}: {total} contributions.")
    return finish(ctx, y + 26, title, desc, parts, extra_css + REDUCED)


def snake(m: dict, ctx: Ctx) -> str:
    return heatmap(m, ctx, snake_mode=True)


def _snake(ctx: Ctx, cells, centre, geo, pitch, cell):
    """SMIL moves the body; CSS keyframes dim eaten cells so reduced-motion can stop them."""
    active = [(wk, rw) for wk, rw, _, c in cells if c > 0]
    active.sort(key=lambda t: (t[0], t[1] if t[0] % 2 == 0 else -t[1]))
    first, last = geo[0], geo[-1]
    sx, sy = first["x0"] - 14, first["y0"] + 7 * pitch + 4
    points = [(sx, sy)]
    for key in active:
        tx, ty = centre[key]
        px, py = points[-1]
        if px != tx and py != ty:
            points.append((tx, py))
        points.append((tx, ty))
    ey = last["y0"] + 7 * pitch + 4
    if points[-1][1] != ey:
        points.append((points[-1][0], ey))
    points.append((last["x0"] + (last["last"] - last["first"]) * pitch + 4, ey))
    seg = [math.hypot(x2 - x1, y2 - y1) for (x1, y1), (x2, y2) in zip(points, points[1:])]
    length = sum(seg) or 1.0
    dur = round(min(max(length / 60.0 / TRAVEL, 10.0), 40.0), 1)
    reach, acc = {}, 0.0
    for p2, s in zip(points[1:], seg):
        acc += s
        reach.setdefault(p2, acc / length)
    rules = []
    for wk, rw in active:
        t = min(max(reach.get(centre[(wk, rw)], 0.0) * TRAVEL, 0.001), TRAVEL) * 100
        name = f"e{wk}-{rw}"
        rules.append(f"@keyframes {name}{{0%,{t:.2f}%{{opacity:1}}{t + 0.01:.2f}%,97%{{opacity:.15}}100%{{opacity:1}}}}"
                     f".c{wk}-{rw}{{animation:{name} {num(dur)}s linear infinite}}")
    d = "M" + " L".join(f"{num(x)} {num(y)}" for x, y in points)
    lag = pitch / (length / (dur * TRAVEL))
    body = []
    for i in reversed(range(6)):
        size = cell * (1.05 - i * 0.07)
        begin = f"{num(-(dur - i * lag) if i else 0)}s"
        motion = el("animateMotion", None, path=d, dur=f"{num(dur)}s", repeatCount="indefinite", begin=begin,
                    calcMode="linear", keyPoints="0;1;1", keyTimes=f"0;{TRAVEL};1")
        fade = el("animate", None, attributeName="fill-opacity", values="0;1;1;0;0",
                  keyTimes=f"0;0.02;{TRAVEL - 0.02:.2f};{TRAVEL};1", dur=f"{num(dur)}s", begin=begin,
                  repeatCount="indefinite")
        body.append(el("rect", [motion, fade], x=num(-size / 2), y=num(-size / 2), width=num(size), height=num(size),
                       rx=num(size * 0.3), fill=ctx.c["accent"] if i == 0 else ctx.c["accent_alt"],
                       fill_opacity="0", opacity=num(1 - i * 0.11)))
    # SMIL cannot be paused from CSS, so reduced motion hides the body entirely.
    rules.append("@media (prefers-reduced-motion:reduce){.snake{display:none}}")
    return [g(body, class_="snake")], "".join(rules)


# --- Year calendar ---------------------------------------------------------------------------

def year_calendar(m: dict, ctx: Ctx) -> str:
    as_of: dt.date = m["as_of"]
    year = as_of.year
    cal: an.Calendar = m["calendar"]
    th = m["thresholds"]
    cols = ctx.columns(6, 4, 3)
    gap = 14 if ctx.narrow else 26
    block_w = (ctx.inner - gap * (cols - 1)) / cols
    pitch = block_w / 7
    cell = pitch * 0.8
    letters = pitch >= 14
    block_h = 22 + (22 if letters else 8) + 6 * pitch + 20
    parts, y = head(ctx, f"{year} calendar", f"Month by month · {fmt_int(m['ytd']['current'])} contributions so far")
    for i in range(12):
        bx = ctx.P + (i % cols) * (block_w + gap)
        by = y + (i // cols) * block_h
        first = dt.date(year, i + 1, 1)
        days_in = pycal.monthrange(year, i + 1)[1]
        parts.append(text(bx, by + 12, MONTHS[i], class_="tx b", font_size=T_BODY))
        if first <= as_of:
            total = cal.total(first, min(dt.date(year, i + 1, days_in), as_of))
            parts.append(text(bx + block_w, by + 12, compact(total), class_="mono mu", font_size=T_SMALL, text_anchor="end"))
        gy = by + 24
        if letters:
            for d, letter in enumerate("MTWTFSS"):
                parts.append(text(bx + d * pitch + cell / 2, gy + 11, letter, class_="sb", font_size=T_LABEL, text_anchor="middle"))
            gy += 20
        for day_no in range(days_in):
            day = first + dt.timedelta(days=day_no)
            slot = first.weekday() + day_no
            x, yy = bx + (slot % 7) * pitch, gy + (slot // 7) * pitch
            if day > as_of:
                parts.append(rect(x + 0.5, yy + 0.5, cell - 1, cell - 1, rx=cell * 0.2, stroke=ctx.c["border"], stroke_dasharray="2 2"))
                continue
            parts.append(rect(x, yy, cell, cell, rx=cell * 0.2, fill=ctx.c["heat"][an.level(cal.count(day), th)]))
            if day == as_of:
                parts.append(rect(x - 2, yy - 2, cell + 4, cell + 4, rx=cell * 0.3, stroke=ctx.c["accent"], stroke_width=1.5))
    y = y + math.ceil(12 / cols) * block_h + 8
    lg, _ = legend_scale(ctx, ctx.P, y, th)
    parts.append(lg)
    nt, y = note(ctx, y + 28, "Weeks start on Monday. Dashed cells are future days; the outlined cell is today.")
    parts.append(nt)
    desc = f"Month-by-month contribution calendar for {year} up to {as_of.isoformat()}."
    return finish(ctx, y + 26, f"{year} contribution calendar", desc, parts)


# --- Isometric -------------------------------------------------------------------------------

def isometric(m: dict, ctx: Ctx) -> str:
    cells = _grid_days(m)
    th = m["thresholds"]
    peak = max([c for *_, c in cells] + [1])
    parts, y = head(ctx, "Isometric view", "53 weeks · bar height ∝ √ daily contributions")
    area_w = ctx.inner * (0.7 if ctx.wide else 1.0)
    a = area_w / 61.0
    b = a / 2
    max_h = a * 9
    ox, oy = ctx.P + 7 * a, y + max_h + 8
    for week, row, day, count in sorted(cells, key=lambda t: (t[0] + t[1], t[0])):
        lvl = an.level(count, th)
        cx, cy = ox + (week - row) * a, oy + (week + row) * b
        hh = 0.8 if count == 0 else 2 + math.sqrt(count / peak) * max_h
        k = 0.88
        top = [(cx, cy - b * k - hh), (cx + a * k, cy - hh), (cx, cy + b * k - hh), (cx - a * k, cy - hh)]
        left = [top[3], top[2], (top[2][0], top[2][1] + hh), (top[3][0], top[3][1] + hh)]
        right = [top[2], top[1], (top[1][0], top[1][1] + hh), (top[2][0], top[2][1] + hh)]
        parts.append(polygon(left, fill=ctx.c["iso_left"][lvl]))
        parts.append(polygon(right, fill=ctx.c["iso_right"][lvl]))
        parts.append(polygon(top, fill=ctx.c["heat"][lvl]))
    graphic_bottom = oy + 60 * b + 6
    cons = m["consistency"]
    stats = [("Contributions", fmt_int(m["total365"]), "last 365 days"),
             ("Active days", f"{cons['active_days']}", f"of {cons['days']} days"),
             ("Active weeks", f"{cons['active_weeks']}", f"of {cons['weeks']} weeks"),
             ("Median", num(cons["median_active"]), "per active day")]
    if ctx.wide:
        sx = ctx.P + area_w + 28
        for i, (k, v, sub) in enumerate(stats):
            yy = y + 14 + i * 68
            parts.append(text(sx, yy, k, class_="mu", font_size=T_BODY))
            parts.append(text(sx, yy + 32, v, class_="tx b", font_size=26))
            parts.append(text(sx + text_width(v, 26, 600) + 8, yy + 32, sub, class_="sb", font_size=T_SMALL))
        y = max(graphic_bottom, y + 14 + 4 * 68) + 6
    else:
        y = graphic_bottom + 12
        cols = ctx.columns(4, 2, 2)
        for i, x, w in grid(ctx, 4, cols):
            k, v, sub = stats[i]
            parts.append(tile(ctx, x, y + (i // cols) * 106, w, 94, k, v, sub, value_size=24))
        y += math.ceil(4 / cols) * 106 + 4
    nt, y = note(ctx, y + 10, "Rendered from anonymous daily totals; height reflects contribution count, not time spent.")
    parts.append(nt)
    desc = "Isometric 3D bar landscape of daily contributions over the last 53 weeks."
    return finish(ctx, y + 26, "Isometric contribution view", desc, parts)


# --- Rolling windows -------------------------------------------------------------------------

def _bars(ctx: Ctx, days, x: float, y: float, w: float, h: float, avg: int = 0) -> List[str]:
    peak = max([c for _, c in days] + [1])
    n = len(days)
    pitch = w / n
    bw = max(pitch * (0.72 if n <= 31 else 0.62), 1.2)
    parts = [line(x, y + h, x + w, y + h, stroke=ctx.c["border"]),
             line(x, y, x + w, y, stroke=ctx.c["border"], stroke_dasharray="2 4"),
             text(x + w, y - 8, f"peak {peak}/day", class_="sb", font_size=T_SMALL, text_anchor="end")]
    for i, (_, c) in enumerate(days):
        if c:
            bh = max((c / peak) * h, 2)
            parts.append(rect(x + i * pitch, y + h - bh, bw, bh, rx=min(bw / 2, 2), fill=ctx.c["accent"]))
    if avg and n > avg:
        pts = []
        for i in range(n):
            chunk = [c for _, c in days[max(0, i - avg + 1):i + 1]]
            pts.append((x + i * pitch + bw / 2, y + h - (sum(chunk) / len(chunk)) / peak * h))
        parts.append(path("M" + " L".join(f"{num(px)} {num(py)}" for px, py in pts), stroke=ctx.c["accent_alt"],
                          stroke_width=2, stroke_linejoin="round", fill="none"))
    parts.append(text(x, y + h + 21, fmt_date(days[0][0], False), class_="sb", font_size=T_SMALL))
    parts.append(text(x + w, y + h + 21, fmt_date(days[-1][0], False), class_="sb", font_size=T_SMALL, text_anchor="end"))
    return parts


def rolling(m: dict, ctx: Ctx) -> str:
    parts, y = head(ctx, "Rolling windows", f"Ending {fmt_date(m['as_of'])} · compared with the preceding window")
    cols = 2 if ctx.wide else 1
    block_h = 248
    for i, x, w in grid(ctx, 2, cols, gap=40):
        key, gkey, title, avg = (("last30", "growth30", "Last 30 days", 0), ("last90", "growth90", "Last 90 days", 7))[i]
        by = y + (i // cols) * (block_h + 16)
        days = m[key]
        total = sum(c for _, c in days)
        active = sum(1 for _, c in days if c)
        parts.append(label(x, by + 10, title))
        parts.append(text(x, by + 48, fmt_int(total), class_="tx b", font_size=T_VALUE))
        parts.append(text(x + text_width(fmt_int(total), T_VALUE, 600) + 10, by + 48, f"in {active} active days",
                          class_="mu", font_size=T_BODY))
        dtxt, tone = delta_text(m[gkey])
        parts.append(text(x, by + 74, dtxt, class_=tone, font_size=T_SMALL))
        parts += _bars(ctx, days, x, by + 116, w, 96, avg)
    y += math.ceil(2 / cols) * (block_h + 16) - 2
    nt, y = note(ctx, y, "Bars are daily totals; the purple line is a 7-day moving average. A percentage change is "
                         "shown only when the previous window has at least 30 contributions.")
    parts.append(nt)
    desc = (f"Last 30 days: {sum(c for _, c in m['last30'])} contributions; last 90 days: "
            f"{sum(c for _, c in m['last90'])}; ending {m['as_of'].isoformat()}.")
    return finish(ctx, y + 26, "Rolling 30 and 90 day activity", desc, parts)


def _percentages(values: List[int]) -> List[int]:
    """Whole percentages that sum to 100 (largest-remainder method); all zeros stay zero."""
    total = sum(values)
    if not total:
        return [0] * len(values)
    raw = [v * 100 / total for v in values]
    floors = [int(r) for r in raw]
    for i in sorted(range(len(raw)), key=lambda i: (-(raw[i] - floors[i]), i))[:100 - sum(floors)]:
        floors[i] += 1
    return floors


# --- Patterns --------------------------------------------------------------------------------

def _hbars(ctx: Ctx, rows, x: float, y: float, w: float, tone: str, label_w: float = 44, row_h: float = 27,
           fmt=fmt_int) -> Tuple[List[str], float]:
    """rows: (name, value) or (name, value, display text)."""
    rows = [(r[0], r[1], r[2] if len(r) > 2 else fmt(r[1])) for r in rows]
    peak = max([v for _, v, _ in rows] + [1])
    value_w = max(text_width(shown, T_SMALL) for _, _, shown in rows) + 12
    bar_w = w - label_w - value_w
    parts = []
    for i, (name, v, shown) in enumerate(rows):
        yy = y + i * row_h
        parts.append(text(x, yy + 13, name, class_="mu", font_size=T_SMALL))
        parts.append(rect(x + label_w, yy + 2, bar_w, 12, rx=6, fill=ctx.c["heat"][0]))
        if v:
            parts.append(rect(x + label_w, yy + 2, max(bar_w * v / peak, 6), 12, rx=6, fill=ctx.c[tone]))
        parts.append(text(x + w, yy + 13, shown, class_="mono tx", font_size=T_SMALL, text_anchor="end"))
    return parts, y + len(rows) * row_h


def patterns(m: dict, ctx: Ctx) -> str:
    parts, y = head(ctx, "Activity patterns", "Last 12 months · UTC")
    months = m["monthly"]
    left_w = ctx.inner * 0.6 if ctx.wide else ctx.inner
    parts.append(label(ctx.P, y + 10, "Contributions per month"))
    top = y + 30
    if ctx.narrow:
        rows = [(f"{MONTHS[int(k[5:]) - 1]} {k[2:4]}", v) for k, v in months]
        hb, left_end = _hbars(ctx, rows, ctx.P, top, left_w, "accent", label_w=62)
        parts += hb
    else:
        ch = 150
        peak = max([t for _, t in months] + [1])
        pitch = left_w / 12
        base = top + 20 + ch
        parts.append(line(ctx.P, base, ctx.P + left_w, base, stroke=ctx.c["border"]))
        for i, (key, total) in enumerate(months):
            bh = total / peak * ch
            x = ctx.P + i * pitch
            if total:
                parts.append(rect(x + pitch * 0.18, base - max(bh, 2), pitch * 0.64, max(bh, 2), rx=3,
                                  fill=ctx.c["accent"] if i == 11 else ctx.c["heat"][3]))
            parts.append(text(x + pitch / 2, base - bh - 7, compact(total), class_="mono mu",
                              font_size=T_LABEL, text_anchor="middle"))
            parts.append(text(x + pitch / 2, base + 20, MONTHS[int(key[5:]) - 1], class_="sb", font_size=T_LABEL,
                              text_anchor="middle"))
        left_end = base + 26
    week = m["weekday"]
    shares = _percentages(week)
    if ctx.wide:
        rx, ry, rw = ctx.P + left_w + 40, y, ctx.inner - left_w - 40
    else:
        rx, ry, rw = ctx.P, left_end + 18, ctx.inner
    parts.append(label(rx, ry + 10, "Share by weekday"))
    rows = [(name, v, f"{share}%") for name, v, share in zip(WEEKDAYS, week, shares)]
    hb, end = _hbars(ctx, rows, rx, ry + 30, rw, "accent_alt")
    parts += hb
    y = max(left_end, end) + 18
    nt, y = note(ctx, y, f"{MONTHS[m['as_of'].month - 1]} is partial. Weekday shares cover the last 365 days.")
    parts.append(nt)
    desc = "Contributions per month for the last 12 months and the share of contributions by weekday."
    return finish(ctx, y + 26, "Activity patterns", desc, parts)


# --- Trends ----------------------------------------------------------------------------------

def trends(m: dict, ctx: Ctx) -> str:
    parts, y = head(ctx, "Trends and consistency", f"As of {fmt_date(m['as_of'])}")
    years = m["years"]
    peak = max([t for _, t in years] + [1])
    chart_w = 350 if ctx.wide else ctx.inner
    ch = 150
    parts.append(label(ctx.P, y + 10, "Contributions per year"))
    top = y + 40
    pitch = chart_w / max(len(years), 1)
    parts.append(line(ctx.P, top + ch, ctx.P + chart_w, top + ch, stroke=ctx.c["border"]))
    for i, (year, total) in enumerate(years):
        bh = math.sqrt(total / peak) * ch if total else 0
        x = ctx.P + i * pitch
        current = year == m["as_of"].year
        if total:
            parts.append(rect(x + pitch * 0.2, top + ch - max(bh, 2), pitch * 0.6, max(bh, 2), rx=3,
                              fill=ctx.c["accent"] if current else ctx.c["heat"][2]))
        parts.append(text(x + pitch / 2, top + ch - bh - 8, compact(total), class_="mono tx", font_size=T_LABEL,
                          text_anchor="middle"))
        parts.append(text(x + pitch / 2, top + ch + 21, str(year) + ("*" if current else ""), class_="sb",
                          font_size=T_LABEL, text_anchor="middle"))
    chart_end = top + ch + 30
    s, c, ytd = m["streaks"], m["consistency"], m["ytd"]
    longest = "—"
    if s["longest_start"]:
        a, b = dt.date.fromisoformat(s["longest_start"]), dt.date.fromisoformat(s["longest_end"])
        longest = f"{fmt_date(a, False)} – {fmt_date(b, False)}"
    current_sub = "none active" if not s["current"] else f"since {fmt_date(dt.date.fromisoformat(s['current_start']), False)}"
    tiles = [
        ("Current streak", f"{s['current']} days", current_sub),
        ("Longest streak", f"{s['longest']} days", longest),
        (f"{ytd['year']} so far", fmt_int(ytd["current"]), f"{ytd['year'] - 1} same period: {fmt_int(ytd['previous_same_period'])}"),
        ("Active days", fmt_int(c["active_days"]), f"{c['active_ratio']:g}% of {c['days']}"),
        ("Active weeks", f"{c['active_weeks']}", f"of {c['weeks']} weeks"),
        ("Median", num(c["median_active"]), "per active day"),
    ]
    if ctx.wide:
        tx0, tw_total, ty, cols = ctx.P + chart_w + 32, ctx.inner - chart_w - 32, y, 2
    else:
        tx0, tw_total, ty, cols = ctx.P, ctx.inner, chart_end + 8, ctx.columns(2, 3, 2)
    th_ = 100
    for i, x, w in grid(ctx, len(tiles), cols, x0=tx0, width=tw_total):
        t, v, sub = tiles[i]
        if text_width(sub, T_SMALL) > w - 30:
            sub = sub.replace(" same period", "")
        parts.append(tile(ctx, x, ty + (i // cols) * (th_ + 12), w, th_, t, v, sub, value_size=26))
    tiles_end = ty + math.ceil(len(tiles) / cols) * (th_ + 12) - 12
    y = max(chart_end, tiles_end) + 30
    dtxt, tone = delta_text(an.growth(ytd["current"], ytd["previous_same_period"]))
    parts.append(text(ctx.P, y, dtxt.replace("previous window", f"same period of {ytd['year'] - 1}"), class_=tone,
                      font_size=T_SMALL))
    nt, y = note(ctx, y + 24, "* Year to date. Bars use a square-root scale; labels show exact values. A streak counts "
                              "consecutive UTC days with a contribution; an empty today does not end it.")
    parts.append(nt)
    desc = (f"Yearly contribution totals; current streak {s['current']} days, longest {s['longest']} days; "
            f"{c['active_days']} active days in the last 365.")
    return finish(ctx, y + 26, "Trends and consistency", desc, parts)
