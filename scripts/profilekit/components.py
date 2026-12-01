"""Shared visual language: frame, typography roles, tiles, pills, bars, icons."""

from __future__ import annotations

from typing import List, Optional

from .svg import circle, g, line, num, path, rect, text, text_width

W = 880          # canvas width of every panel
PAD = 24         # outer padding
RADIUS = 14


class Ctx:
    def __init__(self, mode: str, theme: dict, fonts: dict):
        self.mode = mode
        self.c = theme
        self.fonts = fonts


def css(ctx: Ctx, extra: str = "") -> str:
    c, f = ctx.c, ctx.fonts
    return (
        f"text{{font-family:{f['sans']}}}"
        f".mono{{font-family:{f['mono']}}}"
        f".tx{{fill:{c['text']}}}.mu{{fill:{c['muted']}}}.sb{{fill:{c['subtle']}}}"
        f".ac{{fill:{c['accent']}}}.ac2{{fill:{c['accent_alt']}}}.po{{fill:{c['positive']}}}.ne{{fill:{c['negative']}}}"
        f".lb{{font-family:{f['mono']};font-size:11px;letter-spacing:.08em;fill:{c['muted']}}}"
        f".b{{font-weight:600}}"
        + extra
    )


def frame(ctx: Ctx, height: int, title: str, meta: str = "") -> List[str]:
    """Panel surface with title row. Content starts at y=64."""
    c = ctx.c
    parts = [
        rect(0.5, 0.5, W - 1, height - 1, rx=RADIUS, fill=c["surface"], stroke=c["border"]),
        text(PAD, 38, title, class_="tx b", font_size=17),
    ]
    if meta:
        parts.append(text(W - PAD, 38, meta, class_="mono sb", font_size=11.5, text_anchor="end"))
    parts.append(line(PAD, 54, W - PAD, 54, stroke=c["border"]))
    return parts


def label(x: float, y: float, value: str, anchor: str = "start") -> str:
    return text(x, y, value.upper(), class_="lb", text_anchor=anchor)


def pill(ctx: Ctx, x: float, y: float, value: str, tone: str = "muted", anchor: str = "start", size: float = 10.5) -> str:
    """Small outlined tag; (x, y) is the top-left (or top-right with anchor=end)."""
    w = text_width(value, size, mono=True) + 14
    left = x - w if anchor == "end" else x
    color = ctx.c[tone]
    return g([
        rect(left, y, w, 18, rx=9, stroke=ctx.c["border"], fill=ctx.c["surface_alt"]),
        text(left + 7, y + 12.5, value, class_="mono", font_size=size, fill=color),
    ])


def pill_width(value: str, size: float = 10.5) -> float:
    return text_width(value, size, mono=True) + 14


def tile(ctx: Ctx, x: float, y: float, w: float, h: float, title: str, value: str, sub: str = "",
         scope: str = "", value_tone: str = "tx", value_size: float = 28) -> str:
    parts = [
        rect(x, y, w, h, rx=10, fill=ctx.c["surface_alt"], stroke=ctx.c["border"]),
        text(x + 14, y + 24, title, class_="mu", font_size=12.5),
        text(x + 14, y + 24 + value_size + 6, value, class_=f"{value_tone} b", font_size=value_size),
    ]
    if sub:
        parts.append(text(x + 14, y + h - 12, sub, class_="sb", font_size=11.5))
    if scope:
        # Top-right when the title leaves room, else bottom-right beside the subtitle, else omitted.
        pw = pill_width(scope, 9.5)
        if 14 + text_width(title, 12.5) + 8 + pw + 10 <= w:
            parts.append(pill(ctx, x + w - 10, y + 10, scope, anchor="end", size=9.5))
        elif 14 + text_width(sub, 11.5) + 8 + pw + 10 <= w:
            parts.append(pill(ctx, x + w - 10, y + h - 27, scope, anchor="end", size=9.5))
    return g(parts)


def bar_track(ctx: Ctx, x: float, y: float, w: float, h: float, fraction: float, tone: str = "accent") -> str:
    fill_w = max(0.0, min(fraction, 1.0)) * w
    parts = [rect(x, y, w, h, rx=h / 2, fill=ctx.c["heat"][0])]
    if fill_w > 0:
        parts.append(rect(x, y, max(fill_w, h), h, rx=h / 2, fill=ctx.c[tone]))
    return g(parts)


def delta_text(growth: dict) -> tuple:
    """(text, tone) for a growth dict; suppressed percentages are stated, not hidden."""
    d = growth["delta"]
    sign = "+" if d > 0 else ""
    arrow = "▲" if d > 0 else ("▼" if d < 0 else "■")
    tone = "po" if d > 0 else ("ne" if d < 0 else "sb")
    if growth["pct"] is None:
        return f"{arrow} {sign}{d:,} vs previous (baseline under 30, % not shown)", tone
    if growth["pct"] >= 400:
        return f"{arrow} {growth['current'] / growth['previous']:.1f}× previous ({sign}{d:,})", tone
    return f"{arrow} {sign}{growth['pct']:g}% vs previous ({sign}{d:,})", tone


def icon(ctx: Ctx, kind: str, x: float, y: float, size: float = 20, tone: str = "accent") -> str:
    """Geometric line icons on a 20x20 grid, drawn in a single accent stroke."""
    s = size / 20.0
    stroke = ctx.c[tone]
    shapes = {
        "server": "M3 3h14v5H3zM3 12h14v5H3zM6 5.5h.01M6 14.5h.01",
        "database": "M3 5c0-1.7 3.1-3 7-3s7 1.3 7 3-3.1 3-7 3-7-1.3-7-3zM3 5v10c0 1.7 3.1 3 7 3s7-1.3 7-3V5M3 10c0 1.7 3.1 3 7 3s7-1.3 7-3",
        "window": "M2 4h16v12H2zM2 7.5h16M5 5.8h.01M7.5 5.8h.01",
        "phone": "M6 2h8v16H6zM9 15.5h2",
        "stack": "M10 2l8 4-8 4-8-4zM2 10l8 4 8-4M2 14l8 4 8-4",
        "check": "M3 10.5l4.5 4.5L17 5.5",
        "shield": "M10 2l7 3v5c0 4.2-3 7-7 8-4-1-7-3.8-7-8V5zM7 10l2 2 4-4",
        "spark": "M10 2v4M10 14v4M2 10h4M14 10h4M4.3 4.3l2.8 2.8M12.9 12.9l2.8 2.8M4.3 15.7l2.8-2.8M12.9 7.1l2.8-2.8",
        "pulse": "M2 10h4l2-5 4 10 2-5h4",
        "market": "M3 7h14l-1.5 10h-11zM7 7V5a3 3 0 0 1 6 0v2",
        "family": "M7 6.5a2.5 2.5 0 1 0 0-.01zM14 8a2 2 0 1 0 0-.01zM2.5 17c0-3 2-5 4.5-5s4.5 2 4.5 5M11.5 13.2c.7-.7 1.5-1.2 2.5-1.2 2 0 3.5 1.8 3.5 5",
        "mobility": "M3 13l1.8-5.2A2 2 0 0 1 6.7 6.5h6.6a2 2 0 0 1 1.9 1.3L17 13v3H3zM3 13h14M6 16v1.5M14 16v1.5M6 10.5h.01M14 10.5h.01",
    }
    d = shapes.get(kind, shapes["stack"])
    return path(d, transform=f"translate({num(x)} {num(y)}) scale({num(s)})", stroke=stroke, stroke_width=num(1.6 / s),
                stroke_linecap="round", stroke_linejoin="round", fill="none")


def legend_scale(ctx: Ctx, right: float, y: float, cell: float = 11) -> str:
    parts = [text(right - 5 * (cell + 3) - 8, y + cell - 1.5, "Less", class_="sb", font_size=11, text_anchor="end")]
    for i in range(5):
        parts.append(rect(right - (5 - i) * (cell + 3), y, cell, cell, rx=2.5, fill=ctx.c["heat"][i]))
    parts.append(text(right + 5, y + cell - 1.5, "More", class_="sb", font_size=11))
    return g(parts)


def note(y: float, value: str, x: float = PAD) -> str:
    return text(x, y, value, class_="sb", font_size=11.5)


def dot(ctx: Ctx, x: float, y: float, r: float, tone: str) -> str:
    return circle(x, y, r, fill=ctx.c[tone])


def unavailable(ctx: Ctx, x: float, y: float, w: float, h: float, heading: str, reason: str) -> str:
    return g([
        rect(x, y, w, h, rx=10, fill=ctx.c["surface_alt"], stroke=ctx.c["border"], stroke_dasharray="4 4"),
        text(x + 16, y + h / 2 - 4, heading, class_="mu b", font_size=13),
        text(x + 16, y + h / 2 + 14, reason, class_="sb", font_size=11.5),
    ])


def optional(value: Optional[str]) -> str:
    return value if value else "—"
