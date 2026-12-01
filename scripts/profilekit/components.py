"""Shared visual language for every panel, in three layouts.

GitHub scales README images to the column width, which ranges from 238 px (320 px phone) to 846 px.
Each panel is therefore rendered at three canvas widths and selected with <picture> media queries so the
effective scale stays within roughly 0.75x-1.4x. Type sizes are in canvas units; the smallest is 13.5.
"""

from __future__ import annotations

from typing import List, Tuple

from .svg import document, g, line, num, path, rect, text, text_width

LAYOUTS = {"narrow": 320, "medium": 560, "wide": 880}

# Type scale (canvas units). MIN_TEXT is the floor for any rendered text.
T_TITLE, T_VALUE, T_LEAD, T_BODY, T_SMALL, T_LABEL = 19, 30, 16, 15, 14, 13.5
MIN_TEXT = 13.5


class Ctx:
    def __init__(self, mode: str, theme: dict, fonts: dict, layout: str = "wide", icons: dict = None):
        self.mode = mode
        self.c = theme
        self.fonts = fonts
        self.layout = layout
        self.W = LAYOUTS[layout]
        self.P = 20 if layout == "narrow" else 24
        self.icons = icons or {}

    @property
    def narrow(self) -> bool:
        return self.layout == "narrow"

    @property
    def wide(self) -> bool:
        return self.layout == "wide"

    @property
    def inner(self) -> float:
        return self.W - 2 * self.P

    def columns(self, wide: int, medium: int, narrow: int) -> int:
        return {"wide": wide, "medium": medium, "narrow": narrow}[self.layout]


def css(ctx: Ctx, extra: str = "") -> str:
    c, f = ctx.c, ctx.fonts
    return (
        f"text{{font-family:{f['sans']}}}"
        f".mono{{font-family:{f['mono']}}}"
        f".tx{{fill:{c['text']}}}.mu{{fill:{c['muted']}}}.sb{{fill:{c['subtle']}}}"
        f".ac{{fill:{c['accent']}}}.ac2{{fill:{c['accent_alt']}}}.po{{fill:{c['positive']}}}.ne{{fill:{c['negative']}}}"
        f".lb{{font-family:{f['mono']};font-size:{T_LABEL}px;letter-spacing:.06em;fill:{c['muted']}}}"
        f".b{{font-weight:600}}"
        + extra
    )


def wrap(value: str, width: float, size: float, mono: bool = False) -> List[str]:
    lines, cur = [], ""
    for word in value.split(" "):
        trial = f"{cur} {word}".strip()
        if cur and text_width(trial, size, mono=mono) > width * 0.95:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def head(ctx: Ctx, title: str, meta: str = "") -> Tuple[List[str], float]:
    """Title row (and wrapped meta lines). Returns parts and the y where content starts."""
    P, parts, y = ctx.P, [text(ctx.P, 40, title, class_="tx b", font_size=T_TITLE)], 40
    if meta:
        if ctx.wide and text_width(title, T_TITLE, 600) + text_width(meta, T_SMALL) + 40 < ctx.inner:
            parts.append(text(ctx.W - P, 40, meta, class_="sb", font_size=T_SMALL, text_anchor="end"))
        else:
            for ln in wrap(meta, ctx.inner, T_SMALL):
                y += 21
                parts.append(text(P, y, ln, class_="sb", font_size=T_SMALL))
    y += 16
    parts.append(line(P, y, ctx.W - P, y, stroke=ctx.c["border"]))
    return parts, y + 22


def finish(ctx: Ctx, height: float, title: str, desc: str, parts: List[str], extra_css: str = "") -> str:
    h = int(round(height))
    bg = rect(0.5, 0.5, ctx.W - 1, h - 1, rx=16, fill=ctx.c["surface"], stroke=ctx.c["border"])
    return document(ctx.W, h, title, desc, [bg] + parts, css(ctx, extra_css))


def label(x: float, y: float, value: str, anchor: str = "start") -> str:
    return text(x, y, value.upper(), class_="lb", text_anchor=anchor)


def note(ctx: Ctx, y: float, value: str, x: float = None, width: float = None, tone: str = "sb") -> Tuple[str, float]:
    """Wrapped annotation; returns (svg, baseline of the last line)."""
    x = ctx.P if x is None else x
    lines = wrap(value, width or ctx.inner, T_SMALL)
    parts = [text(x, y + i * 20, ln, class_=tone, font_size=T_SMALL) for i, ln in enumerate(lines)]
    return g(parts), y + 20 * (len(lines) - 1)


def tile(ctx: Ctx, x: float, y: float, w: float, h: float, title: str, value: str, sub: str = "",
         value_tone: str = "tx", value_size: float = T_VALUE) -> str:
    parts = [
        rect(x, y, w, h, rx=12, fill=ctx.c["surface_alt"], stroke=ctx.c["border"]),
        text(x + 16, y + 26, title, class_="mu", font_size=T_BODY),
        text(x + 16, y + 30 + value_size, value, class_=f"{value_tone} b", font_size=value_size),
    ]
    if sub:
        parts.append(text(x + 16, y + h - 15, sub, class_="sb", font_size=T_SMALL))
    return g(parts)


def grid(ctx: Ctx, n: int, cols: int, gap: float = 12, x0: float = None, width: float = None):
    """Yield (index, x, column_width) for n cells laid out in cols columns."""
    x0 = ctx.P if x0 is None else x0
    width = ctx.inner if width is None else width
    cw = (width - gap * (cols - 1)) / cols
    for i in range(n):
        yield i, x0 + (i % cols) * (cw + gap), cw


def bar_track(ctx: Ctx, x: float, y: float, w: float, h: float, fraction: float, tone: str = "accent") -> str:
    fill_w = max(0.0, min(fraction, 1.0)) * w
    parts = [rect(x, y, w, h, rx=h / 2, fill=ctx.c["heat"][0])]
    if fill_w > 0:
        parts.append(rect(x, y, max(fill_w, h), h, rx=h / 2, fill=ctx.c[tone]))
    return g(parts)


def delta_text(growth: dict) -> Tuple[str, str]:
    """Arrow and sign carry the meaning; colour only reinforces it."""
    d = growth["delta"]
    sign = "+" if d > 0 else ""
    arrow = "▲" if d > 0 else ("▼" if d < 0 else "■")
    tone = "po" if d > 0 else ("ne" if d < 0 else "sb")
    if growth["pct"] is None:
        return f"{arrow} {sign}{d:,} vs previous window", tone
    if growth["pct"] >= 400:
        return f"{arrow} {growth['current'] / growth['previous']:.1f}× previous window", tone
    return f"{arrow} {sign}{growth['pct']:g}% vs previous window", tone


# Geometric line icons (20x20 grid) for concepts that have no brand mark.
GLYPHS = {
    "server": "M3 3h14v5H3zM3 12h14v5H3zM6 5.5h.01M6 14.5h.01",
    "database": "M3 5c0-1.7 3.1-3 7-3s7 1.3 7 3-3.1 3-7 3-7-1.3-7-3zM3 5v10c0 1.7 3.1 3 7 3s7-1.3 7-3V5M3 10c0 1.7 3.1 3 7 3s7-1.3 7-3",
    "vector": "M4 16L16 4M16 4h-5M16 4v5M4 16l4-9M4 16l9-4",
    "stream": "M2 6h10l-3-3M18 14H8l3 3M2 14h3M15 6h3",
    "container": "M3 6l7-4 7 4v8l-7 4-7-4zM3 6l7 4 7-4M10 10v8",
    "shield": "M10 2l7 3v5c0 4.2-3 7-7 8-4-1-7-3.8-7-8V5zM7 10l2 2 4-4",
    "spark": "M10 2v4M10 14v4M2 10h4M14 10h4M4.3 4.3l2.8 2.8M12.9 12.9l2.8 2.8M4.3 15.7l2.8-2.8M12.9 7.1l2.8-2.8",
    "layers": "M10 2l8 4-8 4-8-4zM2 10l8 4 8-4M2 14l8 4 8-4",
    "api": "M6 5L2 10l4 5M14 5l4 5-4 5M11.5 3l-3 14",
    "pulse": "M2 10h4l2-5 4 10 2-5h4",
}


def glyph(ctx: Ctx, kind: str, x: float, y: float, size: float = 20, tone: str = "accent") -> str:
    s = size / 20.0
    return path(GLYPHS[kind], transform=f"translate({num(x)} {num(y)}) scale({num(s)})", stroke=ctx.c[tone],
                stroke_width=num(1.6 / s), stroke_linecap="round", stroke_linejoin="round", fill="none")


def brand_icon(ctx: Ctx, slug: str, x: float, y: float, size: float = 20, tone: str = "text") -> str:
    """Monochrome Simple Icons mark (24x24 path) drawn in a theme colour."""
    s = size / 24.0
    return path(ctx.icons[slug]["path"], transform=f"translate({num(x)} {num(y)}) scale({num(s)})", fill=ctx.c[tone])


def legend_scale(ctx: Ctx, x: float, y: float, thresholds: List[int], cell: float = 13) -> Tuple[str, float]:
    """Heat legend with each level's numeric range, so colour is never the only cue."""
    t1, t2, t3 = thresholds
    ranges = ["0", f"1–{t1}", f"{t1 + 1}–{t2}" if t2 > t1 + 1 else f"{t2}",
              f"{t2 + 1}–{t3}" if t3 > t2 + 1 else f"{t3}", f"{t3 + 1}+"]
    parts, cx = [], x
    for i, rng in enumerate(ranges):
        parts.append(rect(cx, y - cell + 2, cell, cell, rx=3, fill=ctx.c["heat"][i]))
        parts.append(text(cx + cell + 5, y, rng, class_="sb", font_size=T_SMALL))
        cx += cell + 5 + text_width(rng, T_SMALL) + 12
    return g(parts), cx - x - 12
