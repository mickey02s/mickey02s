"""Achievements and technology ecosystem."""

from __future__ import annotations

import math
from typing import List

from .components import PAD, W, Ctx, bar_track, css, frame, icon, label, note, pill, pill_width
from .model import fmt_int
from .svg import document, polygon, rect, text


def _hexagon(cx: float, cy: float, r: float) -> List[tuple]:
    return [(cx + r * math.cos(math.radians(60 * i - 90)), cy + r * math.sin(math.radians(60 * i - 90))) for i in range(6)]


def _monogram(name: str) -> str:
    words = [w for w in name.replace("-", " ").split() if w]
    return (words[0][0] + (words[1][0] if len(words) > 1 else words[0][1:2])).upper()


# --- Achievements ----------------------------------------------------------------------------

def achievements(m: dict, ctx: Ctx) -> str:
    c = ctx.c
    ach = m["achievements"]
    items = ach["items"] if ach.get("available") else []
    h = 420
    parts = frame(ctx, h, "Achievements", "Official GitHub achievements and verified portfolio milestones")
    parts.append(label(PAD, 84, "Official GitHub achievements"))
    parts.append(pill(ctx, W - PAD, 71, "SOURCE: PUBLIC GITHUB PROFILE", anchor="end", size=9.5))
    if items:
        tw = (W - 2 * PAD - 3 * 12) / 4
        for i, item in enumerate(items[:4]):
            x, y = PAD + i * (tw + 12), 96
            tier = item["tier"]
            tone = c["accent_alt"] if tier > 1 else c["accent"]
            parts.append(rect(x, y, tw, 92, rx=10, fill=c["surface_alt"], stroke=c["border"]))
            parts.append(polygon(_hexagon(x + 40, y + 46, 26), fill=c["surface"], stroke=tone, stroke_width=1.8))
            parts.append(text(x + 40, y + 51, _monogram(item["name"]), class_="mono b", fill=tone, font_size=14, text_anchor="middle"))
            parts.append(text(x + 78, y + 42, item["name"], class_="tx b", font_size=14 if len(item["name"]) < 16 else 12.5))
            parts.append(text(x + 78, y + 62, f"Tier x{tier}" if tier > 1 else "Unlocked", class_="mu", font_size=12))
    else:
        parts.append(text(PAD, 130, "Unavailable — achievements could not be read from the public profile at refresh time.",
                          class_="sb", font_size=12))
    parts.append(label(PAD, 226, "Portfolio milestones · computed from contribution data"))
    parts.append(pill(ctx, W - PAD, 213, "CUSTOM · NOT ISSUED BY GITHUB", anchor="end", size=9.5))
    ms = m["milestones"]
    tw = (W - 2 * PAD - (len(ms) - 1) * 12) / len(ms)
    for i, item in enumerate(ms):
        x, y = PAD + i * (tw + 12), 238
        parts.append(rect(x, y, tw, 136, rx=10, fill=c["surface_alt"], stroke=c["border"]))
        parts.append(text(x + 14, y + 24, item["label"], class_="mu", font_size=12))
        reached = item["reached"]
        parts.append(text(x + 14, y + 58, fmt_int(item["current"]), class_="tx b", font_size=26))
        parts.append(text(x + 14, y + 78, f"{item['unit']} · ≥ {fmt_int(reached)}" if reached else "first milestone pending",
                          class_="sb", font_size=11))
        parts.append(bar_track(ctx, x + 14, y + 96, tw - 28, 6, item["progress"], tone="accent"))
        nxt = f"next {fmt_int(item['next'])} · {item['progress'] * 100:.0f}%" if item["next"] else "highest milestone reached"
        parts.append(text(x + 14, y + 122, nxt, class_="mono sb", font_size=10.5))
    parts.append(note(h - 16, "Milestones are thresholds over the data shown on this profile; nothing here is self-reported."))
    names = ", ".join(f"{i['name']} (x{i['tier']})" if i["tier"] > 1 else i["name"] for i in items) or "unavailable"
    desc = f"Official GitHub achievements: {names}. Portfolio milestones derived from contribution data."
    return document(W, h, "Achievements", desc, parts, css(ctx))


# --- Technology ecosystem --------------------------------------------------------------------

def technologies(m: dict, ctx: Ctx) -> str:
    c = ctx.c
    groups = m["profile"]["technologies"]
    cols, gap = 4, 12
    cw = (W - 2 * PAD - (cols - 1) * gap) / cols
    layouts, heights = [], []
    for grp in groups:
        x, y, rows = 0.0, 0, []
        for item in grp["items"]:
            w = pill_width(item, 11)
            if x and x + w > cw - 28:
                x, y = 0.0, y + 26
            rows.append((x, y, item))
            x += w + 6
        layouts.append(rows)
        heights.append(y + 26)
    row_heights = [max(heights[r * cols:(r + 1) * cols]) + 70 for r in range(math.ceil(len(groups) / cols))]
    h = 64 + sum(row_heights) + gap * (len(row_heights) - 1) + 40
    parts = frame(ctx, h, "Technology ecosystem", "Grouped by discipline · no proficiency scores")
    for i, grp in enumerate(groups):
        r, col = divmod(i, cols)
        x = PAD + col * (cw + gap)
        y = 66 + sum(row_heights[:r]) + gap * r
        parts.append(rect(x, y, cw, row_heights[r], rx=10, fill=c["surface_alt"], stroke=c["border"]))
        parts.append(icon(ctx, grp["icon"], x + 14, y + 14, 20))
        parts.append(text(x + 44, y + 29, grp["discipline"], class_="tx b", font_size=14))
        for px, py, item in layouts[i]:
            parts.append(pill(ctx, x + 14 + px, y + 50 + py, item, tone="text", size=11))
    parts.append(note(h - 16, "Technologies used in day-to-day engineering work. Listed by discipline, not ranked."))
    desc = "Technology ecosystem: " + "; ".join(f"{g_['discipline']}: {', '.join(g_['items'])}" for g_ in groups) + "."
    return document(W, h, "Technology ecosystem", desc, parts, css(ctx))
