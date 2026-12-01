"""Three visual concepts for owner review (design/concepts branch only).

Every number comes from the same view model as the live profile (data/metrics.json). Snake and 3D
graphics are produced by Platane/snk and yoshi389111/github-profile-3d-contrib in GitHub Actions; the
3D output is post-processed here to remove its public-only radar, language donut and star counters.
"""

from __future__ import annotations

import datetime as dt
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List

from . import analytics as an
from .model import MONTHS, fmt_date, fmt_int
from .svg import circle, el, esc, g, line, num, path, polygon, rect, text, text_width

W = 880
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"
SERIF = "'Iowan Old Style', 'Palatino Linotype', Palatino, Georgia, 'Times New Roman', serif"

CONCEPTS: Dict[str, dict] = {
    "a": {
        "name": "Cyber Engineering",
        "display": SANS,
        "dark": {"bg": "#05070F", "card": "#0B1020", "line": "#1D2A4D", "text": "#EEF2FF", "muted": "#94A3C8",
                 "c1": "#3B82F6", "c2": "#8B5CF6", "c3": "#22D3EE", "gold": "#FBBF24",
                 "heat": ["#111933", "#1E3A8A", "#2563EB", "#3B82F6", "#93C5FD"]},
        "light": {"bg": "#F7F8FF", "card": "#FFFFFF", "line": "#D6DCF5", "text": "#0B1020", "muted": "#4A5578",
                  "c1": "#2563EB", "c2": "#7C3AED", "c3": "#0891B2", "gold": "#B45309",
                  "heat": ["#E8EDF7", "#BFD4FF", "#7DA9FF", "#3B7BF6", "#1D4ED8"]},
    },
    "b": {
        "name": "Futuristic Developer",
        "display": SANS,
        "dark": {"bg": "#0D1117", "card": "#161B22", "line": "#30363D", "text": "#F0F6FC", "muted": "#9AA4B2",
                 "c1": "#22D3EE", "c2": "#A855F7", "c3": "#EC4899", "gold": "#F5C542",
                 "heat": ["#222A35", "#0E4B5A", "#0891B2", "#22D3EE", "#A5F3FC"]},
        "light": {"bg": "#FFFFFF", "card": "#F6F8FA", "line": "#D0D7DE", "text": "#1F2328", "muted": "#59636E",
                  "c1": "#0891B2", "c2": "#9333EA", "c3": "#DB2777", "gold": "#A16207",
                  "heat": ["#EBEDF0", "#A5F3FC", "#22D3EE", "#0891B2", "#155E75"]},
    },
    "c": {
        "name": "Premium Tech Founder",
        "display": SERIF,
        "dark": {"bg": "#0F1115", "card": "#16191F", "line": "#2A2E37", "text": "#F5F1E8", "muted": "#A7A39A",
                 "c1": "#E9C46A", "c2": "#9F8FEF", "c3": "#E9C46A", "gold": "#E9C46A",
                 "heat": ["#1C1F26", "#3B3A5C", "#5E5A9C", "#8B7FD6", "#C4B5FD"]},
        "light": {"bg": "#FBF8F1", "card": "#FFFFFF", "line": "#E6DFD0", "text": "#1C1B19", "muted": "#5F5A50",
                  "c1": "#9A6B12", "c2": "#5B4FB3", "c3": "#9A6B12", "gold": "#9A6B12",
                  "heat": ["#EEF0F4", "#D9D4F5", "#B3A8EC", "#8B7FD6", "#5B4FB3"]},
    },
}


def _doc(w: int, h: int, title: str, desc: str, body: List[str], css: str = "") -> str:
    head = el("title", esc(title), id="title") + el("desc", esc(desc), id="desc")
    style = el("style", css + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}") if True else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-labelledby="title desc" fill="none">' + head + style + "".join(body) + "</svg>\n")


def _grad(gid: str, stops: List[str], x2: str = "1", y2: str = "0") -> str:
    n = len(stops) - 1
    return el("linearGradient", [el("stop", None, offset=num(i / n), stop_color=c) for i, c in enumerate(stops)],
              id=gid, x1="0", y1="0", x2=x2, y2=y2)


def _card(p: dict, w: float, h: float, x: float = 0.5, y: float = 0.5, rx: float = 16, stroke: str = None) -> str:
    return rect(x, y, w - 1, h - 1, rx=rx, fill=p["card"], stroke=stroke or p["line"])


def _font(cid: str) -> str:
    return CONCEPTS[cid]["display"]


# --- Banner ----------------------------------------------------------------------------------

def banner(m: dict, cid: str, mode: str) -> str:
    p, prof = CONCEPTS[cid][mode], m["profile"]
    h = 240
    defs = [_grad("hero", [p["c1"], p["c2"], p["c3"]]), _grad("fade", [p["bg"], p["card"]], x2="0", y2="1")]
    body, css = [], ""
    if cid == "a":
        # Neon grid with travelling pulses.
        body.append(rect(0, 0, W, h, rx=22, fill=p["bg"]))
        grid = []
        for x in range(0, W + 1, 40):
            grid.append(line(x, 0, x, h, stroke=p["line"], stroke_width=0.6))
        for y in range(0, h + 1, 40):
            grid.append(line(0, y, W, y, stroke=p["line"], stroke_width=0.6))
        body.append(g(grid, opacity="0.7"))
        css += ("@keyframes run{from{stroke-dashoffset:0}to{stroke-dashoffset:-600}}"
                ".pulse{stroke-dasharray:60 540;animation:run 4s linear infinite}"
                ".p2{animation-delay:-1.3s}.p3{animation-delay:-2.6s}")
        for i, (y, cls) in enumerate(((40, "pulse"), (120, "pulse p2"), (200, "pulse p3"))):
            body.append(line(0, y, W, y, stroke="url(#hero)", stroke_width=2, class_=cls))
        body.append(rect(0, 0, W, h, rx=22, stroke="url(#hero)", stroke_width=2))
        body.append(text(48, 112, prof["name"], font_family=_font(cid), font_size=64, font_weight=800,
                         fill="url(#hero)", letter_spacing="-0.03em"))
        body.append(text(52, 156, "SOFTWARE ENGINEER · SYSTEM ARCHITECT · INNOVIO", font_family=MONO, font_size=15,
                         fill=p["muted"], letter_spacing="0.18em"))
        body.append(text(52, 196, f"github.com/{m['login']}", font_family=MONO, font_size=14, fill=p["c3"]))
        css += "@keyframes spin{to{transform:rotate(360deg)}}.orb{transform-origin:730px 120px;animation:spin 18s linear infinite}"
        body.append(circle(730, 120, 82, stroke=p["line"], stroke_width=1.2))
        body.append(circle(730, 120, 82, stroke="url(#hero)", stroke_width=3, stroke_dasharray="90 425", class_="orb"))
        body.append(circle(730, 120, 60, fill=p["card"], stroke=p["line"]))
        body.append(text(730, 124, fmt_int(m["total365"]), font_family=SANS, font_size=28, font_weight=800, fill=p["text"], text_anchor="middle"))
        body.append(text(730, 146, "contributions / 365d", font_family=MONO, font_size=11.5, fill=p["muted"], text_anchor="middle"))
    elif cid == "b":
        # GitHub-native card with an animated gradient wave.
        body.append(rect(0, 0, W, h, rx=22, fill=p["bg"], stroke=p["line"]))
        css += ("@keyframes sway{0%,100%{transform:translateX(0)}50%{transform:translateX(-60px)}}"
                ".wave{animation:sway 9s ease-in-out infinite}.w2{animation-duration:13s;opacity:.55}")
        for cls, base, amp in (("wave", 168, 26), ("wave w2", 184, 18)):
            d = f"M-80 {base} " + " ".join(f"Q {x + 60} {base - amp if (x // 120) % 2 == 0 else base + amp} {x + 120} {base}"
                                          for x in range(-80, W + 160, 120)) + f" L {W + 160} {h} L -80 {h} Z"
            body.append(path(d, fill="url(#hero)", class_=cls, opacity="0.9"))
        body.append(text(W / 2, 98, f"Hi, I'm {prof['name']}", font_family=_font(cid), font_size=48, font_weight=800,
                         fill=p["text"], text_anchor="middle", letter_spacing="-0.02em"))
        body.append(text(W / 2, 132, prof["headline"], font_family=SANS, font_size=18, fill=p["muted"], text_anchor="middle"))
    else:
        # Restrained: monogram ring, serif name, hairline gradient.
        body.append(rect(0, 0, W, h, rx=22, fill=p["bg"], stroke=p["line"]))
        css += "@keyframes spin{to{transform:rotate(360deg)}}.ring{transform-origin:120px 120px;animation:spin 30s linear infinite}"
        body.append(circle(120, 120, 64, stroke="url(#hero)", stroke_width=1.5, stroke_dasharray="2 6", class_="ring"))
        body.append(circle(120, 120, 50, fill=p["card"], stroke=p["line"]))
        initials = "".join(w[0] for w in prof["name"].split()[:2])
        body.append(text(120, 134, initials, font_family=SERIF, font_size=40, fill=p["gold"], text_anchor="middle"))
        body.append(text(220, 108, prof["name"], font_family=SERIF, font_size=54, fill=p["text"], letter_spacing="-0.01em"))
        body.append(line(222, 130, 520, 130, stroke="url(#hero)", stroke_width=1.5))
        body.append(text(222, 162, "Software engineering · Architecture · Innovation", font_family=SANS, font_size=17, fill=p["muted"]))
        body.append(text(222, 190, "Building digital products at Innovio", font_family=SANS, font_size=15, fill=p["gold"]))
    return _doc(W, h, f"{prof['name']} banner", f"{prof['name']}: {prof['headline']}. {prof['tagline']}",
                [el("defs", defs)] + body, css)


# --- Typing identity line --------------------------------------------------------------------

def typing(m: dict, cid: str, mode: str) -> str:
    """Typewriter effect: each line is revealed by an animated clip, one after another (SMIL)."""
    p = CONCEPTS[cid][mode]
    lines = m["profile"]["focus_areas"] + [m["profile"]["tagline"].rstrip(".")]
    h, per = 56, 3.2
    dur = per * len(lines)
    size = 22 if cid != "c" else 21
    family = MONO if cid != "c" else SERIF
    defs, body = [], []
    for i, ln in enumerate(lines):
        w = text_width(ln, size, mono=family == MONO) + 6
        t0, t1, t2, t3 = (i * per) / dur, (i * per + 1.1) / dur, ((i + 1) * per - 0.5) / dur, ((i + 1) * per) / dur
        key = f"0;{t0:.4f};{t1:.4f};{t2:.4f};{t3:.4f};1"
        anim = el("animate", None, attributeName="width", values=f"0;0;{num(w)};{num(w)};0;0", keyTimes=key,
                  dur=f"{num(dur)}s", repeatCount="indefinite")
        x0 = (W - w) / 2
        defs.append(el("clipPath", [el("rect", [anim], x=num(x0), y="0", width="0", height=str(h))], id=f"t{i}"))
        body.append(text(W / 2, 36, ln, font_family=family, font_size=size, fill=p["c1"] if i % 2 == 0 else p["c2"],
                         text_anchor="middle", clip_path=f"url(#t{i})"))
    return _doc(W, h, "Professional identity", " · ".join(lines), [el("defs", defs)] + body)


# --- Achievements and trophies ---------------------------------------------------------------

def _cup(p: dict, cx: float, cy: float, s: float, tone: str) -> List[str]:
    """A simple trophy cup glyph (original drawing)."""
    return [
        path(f"M{num(cx - 18 * s)} {num(cy - 22 * s)}h{num(36 * s)}v{num(10 * s)}c0 {num(14 * s)}-{num(8 * s)} {num(22 * s)}-{num(18 * s)} {num(22 * s)}"
             f"s-{num(18 * s)}-{num(8 * s)}-{num(18 * s)}-{num(22 * s)}z", fill=tone),
        path(f"M{num(cx - 18 * s)} {num(cy - 16 * s)}h-{num(8 * s)}c0 {num(10 * s)} {num(4 * s)} {num(14 * s)} {num(10 * s)} {num(14 * s)}"
             f"M{num(cx + 18 * s)} {num(cy - 16 * s)}h{num(8 * s)}c0 {num(10 * s)}-{num(4 * s)} {num(14 * s)}-{num(10 * s)} {num(14 * s)}",
             stroke=tone, stroke_width=num(2.4 * s), fill="none"),
        rect(cx - 3 * s, cy + 10 * s, 6 * s, 8 * s, fill=tone),
        rect(cx - 12 * s, cy + 18 * s, 24 * s, 5 * s, rx=2 * s, fill=tone),
    ]


def achievements(m: dict, cid: str, mode: str) -> str:
    p = CONCEPTS[cid][mode]
    items = m["achievements"]["items"] if m["achievements"].get("available") else []
    h = 196
    body = [_card(p, W, h, rx=18)]
    body.append(text(28, 40, "Official GitHub achievements", font_family=_font(cid), font_size=20, font_weight=700, fill=p["text"]))
    body.append(text(W - 28, 40, "issued by GitHub", font_family=MONO, font_size=13, fill=p["muted"], text_anchor="end"))
    order = {"gold": 0, "silver": 1, "bronze": 2, "default": 3}
    items = sorted(items, key=lambda i: order.get(i.get("tier_name") or i.get("tier_color") or "default", 3))
    cw = (W - 56 - 3 * 14) / 4
    for i, it in enumerate(items[:4]):
        x, y = 28 + i * (cw + 14), 62
        tier = it.get("tier_name") or it.get("tier_color") or "default"
        tone = p["gold"] if tier == "gold" else (p["c1"] if i % 2 else p["c2"])
        body.append(rect(x, y, cw, 112, rx=14, fill=p["bg"], stroke=tone if tier == "gold" else p["line"],
                         stroke_width=1.8 if tier == "gold" else 1))
        hexa = [(x + 44 + 26 * math.cos(math.radians(60 * k - 90)), y + 56 + 26 * math.sin(math.radians(60 * k - 90))) for k in range(6)]
        body.append(polygon(hexa, fill="none", stroke=tone, stroke_width=2.2))
        body += _cup(p, x + 44, y + 56, 0.55, tone)
        body.append(text(x + 84, y + 46, it["name"], font_family=SANS, font_size=15 if len(it["name"]) < 15 else 12.5,
                         font_weight=700, fill=p["text"]))
        label = {"gold": "Gold tier", "silver": "Silver tier", "bronze": "Bronze tier"}.get(tier, "Unlocked")
        if it.get("tier", 1) > 1:
            label += f" · x{it['tier']}"
        body.append(text(x + 84, y + 68, label, font_family=MONO, font_size=13, fill=tone if tier == "gold" else p["muted"]))
    return _doc(W, h, "Official GitHub achievements",
                "Official GitHub achievements: " + ", ".join(f"{i['name']} ({i.get('tier_name', 'default')})" for i in items), body)


def trophies(m: dict, cid: str, mode: str) -> str:
    """Custom trophies: fixed thresholds over genuine contribution data (documented, not GitHub badges)."""
    p = CONCEPTS[cid][mode]
    s, c = m["streaks"], m["consistency"]
    data = [("Contributions", m["lifetime"], [500, 1000, 2500, 5000]),
            ("Last 365 days", m["total365"], [250, 1000, 2500, 5000]),
            ("Longest streak", s["longest"], [7, 14, 30, 60]),
            ("Active days", c["active_days"], [30, 60, 120, 200]),
            ("Active years", m["active_years"], [2, 4, 6, 8]),
            ("Followers", m["public_totals"]["followers"], [10, 50, 100, 500])]
    h = 190
    body = [_card(p, W, h, rx=18)]
    body.append(text(28, 36, "Custom trophies", font_family=_font(cid), font_size=18, font_weight=700, fill=p["text"]))
    body.append(text(W - 28, 36, "thresholds over real data · not GitHub badges", font_family=MONO, font_size=12.5,
                     fill=p["muted"], text_anchor="end"))
    cw = (W - 56) / len(data)
    tones = [p["c1"], p["c2"], p["c3"], p["gold"]]
    for i, (name, value, th) in enumerate(data):
        level = sum(1 for t in th if value >= t)
        x = 28 + i * cw
        tone = tones[min(level, 4) - 1] if level else p["line"]
        body += _cup(p, x + cw / 2, 100, 0.9, tone)
        body.append(text(x + cw / 2, 152, fmt_int(value), font_family=SANS, font_size=18, font_weight=700, fill=p["text"], text_anchor="middle"))
        body.append(text(x + cw / 2, 172, name, font_family=SANS, font_size=12.5, fill=p["muted"], text_anchor="middle"))
        stars = "★" * level + "☆" * (len(th) - level)
        body.append(text(x + cw / 2, 68, stars, font_family=SANS, font_size=12, fill=tone if level else p["muted"], text_anchor="middle"))
    return _doc(W, h, "Custom contribution trophies", "Custom trophies computed from contribution data: " +
                ", ".join(f"{n} {v}" for n, v, _ in data), body)


# --- Stats and streak cards (two-up) ---------------------------------------------------------

def stats(m: dict, cid: str, mode: str) -> str:
    p = CONCEPTS[cid][mode]
    w, h = 440, 226
    pt, ytd = m["public_totals"], m["ytd"]
    rows = [("Total contributions", fmt_int(m["lifetime"]), p["c1"]),
            (f"Contributions in {ytd['year']}", fmt_int(ytd["current"]), p["c2"]),
            ("Active days (365d)", fmt_int(m["consistency"]["active_days"]), p["c3"]),
            ("Public PRs merged", fmt_int(pt["pull_requests_merged"]), p["c1"]),
            ("Followers", fmt_int(pt["followers"]), p["c2"])]
    body = [el("defs", [_grad("ring", [p["c1"], p["c2"]])]), _card(p, w, h, rx=16)]
    body.append(text(24, 38, f"{m['profile']['name'].split()[0]}'s GitHub stats", font_family=_font(cid), font_size=18,
                     font_weight=700, fill=p["c1"] if cid != "c" else p["gold"]))
    for i, (k, v, tone) in enumerate(rows):
        y = 74 + i * 27
        body.append(circle(30, y - 5, 4, fill=tone))
        body.append(text(44, y, k, font_family=SANS, font_size=14, fill=p["text"]))
        body.append(text(250, y, v, font_family=SANS, font_size=14, font_weight=700, fill=p["text"], text_anchor="end"))
    cx, cy, r = 350, 118, 52
    body.append(circle(cx, cy, r, stroke=p["line"], stroke_width=8))
    frac = min(m["consistency"]["active_days"] / 365, 1)
    arc = 2 * math.pi * r
    body.append(circle(cx, cy, r, stroke="url(#ring)", stroke_width=8, stroke_linecap="round",
                       stroke_dasharray=f"{num(arc * frac)} {num(arc)}", transform=f"rotate(-90 {cx} {cy})"))
    body.append(text(cx, cy + 4, f"{fmt_int(m['total365'])}", font_family=SANS, font_size=22, font_weight=800, fill=p["text"], text_anchor="middle"))
    body.append(text(cx, cy + 24, "last 365 days", font_family=SANS, font_size=11.5, fill=p["muted"], text_anchor="middle"))
    body.append(text(24, h - 14, "Contributions include anonymous private activity · PRs: public repos", font_family=SANS,
                     font_size=11.5, fill=p["muted"]))
    return _doc(w, h, "GitHub stats", f"Total contributions {m['lifetime']}; {ytd['current']} in {ytd['year']}; "
                f"public PRs merged {pt['pull_requests_merged']}; followers {pt['followers']}.", body)


def streak(m: dict, cid: str, mode: str) -> str:
    p = CONCEPTS[cid][mode]
    w, h = 440, 226
    s = m["streaks"]
    body = [el("defs", [_grad("ring", [p["c2"], p["c3"]])]), _card(p, w, h, rx=16)]
    cols = [(73, fmt_int(m["lifetime"]), "Total contributions", f"{m['first_year']} – present"),
            (220, str(s["current"]), "Current streak",
             fmt_date(dt.date.fromisoformat(s["current_start"]), False) + " – today" if s["current"] else "—"),
            (367, str(s["longest"]), "Longest streak",
             f"{fmt_date(dt.date.fromisoformat(s['longest_start']), False)} – {fmt_date(dt.date.fromisoformat(s['longest_end']), False)}"
             if s["longest_start"] else "—")]
    body.append(line(146, 40, 146, 170, stroke=p["line"]))
    body.append(line(294, 40, 294, 170, stroke=p["line"]))
    for i, (cx, value, lab, sub) in enumerate(cols):
        if i == 1:
            body.append(circle(cx, 84, 40, stroke="url(#ring)", stroke_width=5))
            body.append(path(f"M{cx} 30 c 7 8 9 13 4 20 c 5 -2 8 -6 8 -10 c 6 8 4 18 -4 22 c -9 4 -18 -3 -16 -12 c 1 -8 8 -11 8 -20 z",
                             fill=p["c3"]))
            body.append(text(cx, 96, value, font_family=SANS, font_size=30, font_weight=800, fill=p["text"], text_anchor="middle"))
            body.append(text(cx, 152, lab, font_family=SANS, font_size=15, font_weight=700, fill=p["c2"], text_anchor="middle"))
            body.append(text(cx, 174, sub, font_family=SANS, font_size=12, fill=p["muted"], text_anchor="middle"))
        else:
            body.append(text(cx, 96, value, font_family=SANS, font_size=28, font_weight=800, fill=p["text"], text_anchor="middle"))
            body.append(text(cx, 124, lab, font_family=SANS, font_size=14, fill=p["text"], text_anchor="middle"))
            body.append(text(cx, 146, sub, font_family=SANS, font_size=12, fill=p["muted"], text_anchor="middle"))
    return _doc(w, h, "Contribution streaks", f"Total {m['lifetime']} contributions; current streak {s['current']} days; "
                f"longest streak {s['longest']} days.", body)


# --- Heatmap and monthly graph ---------------------------------------------------------------

def heatmap(m: dict, cid: str, mode: str) -> str:
    p = CONCEPTS[cid][mode]
    as_of = m["as_of"]
    end_sunday = as_of - dt.timedelta(days=(as_of.weekday() + 1) % 7)
    start = end_sunday - dt.timedelta(weeks=52)
    th = m["thresholds"]
    h = 214
    body = [_card(p, W, h, rx=18)]
    body.append(text(28, 38, f"{fmt_int(m['total365'])} contributions in the last year", font_family=_font(cid), font_size=18,
                     font_weight=700, fill=p["text"]))
    x0, y0, pitch, cell = 60, 72, 14.8, 11.6
    day = start
    while day <= as_of:
        d = (day - start).days
        wk, row = d // 7, d % 7
        lvl = an.level(m["calendar"].count(day), th)
        body.append(rect(x0 + wk * pitch, y0 + row * pitch, cell, cell, rx=3, fill=p["heat"][lvl]))
        if row == 0 and day.day <= 7 and wk < 52:
            body.append(text(x0 + wk * pitch, y0 - 8, MONTHS[day.month - 1], font_family=SANS, font_size=12, fill=p["muted"]))
        day += dt.timedelta(days=1)
    for r_, n in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        body.append(text(28, y0 + r_ * pitch + 10, n, font_family=SANS, font_size=12, fill=p["muted"]))
    for i in range(5):
        body.append(rect(W - 70 - (5 - i) * 15, h - 26, 11.6, 11.6, rx=3, fill=p["heat"][i]))
    body.append(text(W - 70 - 5 * 15 - 8, h - 16, "Less", font_family=SANS, font_size=12, fill=p["muted"], text_anchor="end"))
    body.append(text(W - 64, h - 16, "More", font_family=SANS, font_size=12, fill=p["muted"]))
    return _doc(W, h, "Contribution heatmap", f"{m['total365']} contributions in the last year.", body)


def monthly(m: dict, cid: str, mode: str) -> str:
    """Activity-graph style: smoothed area over the last 12 months."""
    p = CONCEPTS[cid][mode]
    months = m["monthly"]
    h = 260
    body = [el("defs", [_grad("area", [p["c1"], p["bg"]], x2="0", y2="1"), _grad("stroke", [p["c1"], p["c2"], p["c3"]])]),
            _card(p, W, h, rx=18)]
    body.append(text(28, 38, "Monthly contribution activity", font_family=_font(cid), font_size=18, font_weight=700, fill=p["text"]))
    body.append(text(W - 28, 38, "last 12 months", font_family=MONO, font_size=13, fill=p["muted"], text_anchor="end"))
    x0, x1, top, base = 56, W - 36, 70, 210
    peak = max([v for _, v in months] + [1])
    pts = [(x0 + i * (x1 - x0) / 11, base - (v / peak) * (base - top)) for i, (_, v) in enumerate(months)]
    for frac in (0, 0.5, 1):
        y = base - frac * (base - top)
        body.append(line(x0, y, x1, y, stroke=p["line"], stroke_dasharray="3 5"))
        body.append(text(x0 - 10, y + 4, fmt_int(round(peak * frac)), font_family=MONO, font_size=11.5, fill=p["muted"], text_anchor="end"))
    d = f"M{num(pts[0][0])} {num(pts[0][1])}"
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        mx = (xa + xb) / 2
        d += f" C{num(mx)} {num(ya)} {num(mx)} {num(yb)} {num(xb)} {num(yb)}"
    body.append(path(d + f" L{num(x1)} {base} L{num(x0)} {base} Z", fill="url(#area)", opacity="0.45"))
    body.append(path(d, stroke="url(#stroke)", stroke_width=3, fill="none"))
    for (x, y), (key, v) in zip(pts, months):
        body.append(circle(x, y, 4.5, fill=p["card"], stroke=p["c2"], stroke_width=2))
        body.append(text(x, base + 22, MONTHS[int(key[5:]) - 1], font_family=SANS, font_size=12, fill=p["muted"], text_anchor="middle"))
        if v:
            body.append(text(x, y - 12, fmt_int(v), font_family=SANS, font_size=12, font_weight=700, fill=p["text"], text_anchor="middle"))
    return _doc(W, h, "Monthly activity", "Contributions per month: " + ", ".join(f"{k} {v}" for k, v in months), body)


# --- Isometric (concept C) --------------------------------------------------------------------

def landscape(m: dict, cid: str, mode: str) -> str:
    p = CONCEPTS[cid][mode]
    as_of = m["as_of"]
    end_sunday = as_of - dt.timedelta(days=(as_of.weekday() + 1) % 7)
    start = end_sunday - dt.timedelta(weeks=52)
    th = m["thresholds"]
    cells, day = [], start
    while day <= as_of:
        d = (day - start).days
        cells.append((d // 7, d % 7, m["calendar"].count(day)))
        day += dt.timedelta(days=1)
    peak = max([c for *_, c in cells] + [1])
    h = 420
    body = [_card(p, W, h, rx=18)]
    a = (W - 80) / 61.0
    b = a / 2
    max_h = 120
    ox, oy = 40 + 7 * a, h - 30 - 60 * b
    for wk, row, cnt in sorted(cells, key=lambda t: (t[0] + t[1], t[0])):
        lvl = an.level(cnt, th)
        cx, cy = ox + (wk - row) * a, oy + (wk + row) * b
        hh = 1 if cnt == 0 else 3 + math.sqrt(cnt / peak) * max_h
        k = 0.9
        top = [(cx, cy - b * k - hh), (cx + a * k, cy - hh), (cx, cy + b * k - hh), (cx - a * k, cy - hh)]
        left = [top[3], top[2], (top[2][0], top[2][1] + hh), (top[3][0], top[3][1] + hh)]
        right = [top[2], top[1], (top[1][0], top[1][1] + hh), (top[2][0], top[2][1] + hh)]
        body.append(polygon(left, fill=p["heat"][max(lvl - 1, 0)] if lvl else p["heat"][0], opacity="0.85"))
        body.append(polygon(right, fill=p["heat"][lvl], opacity="0.7"))
        body.append(polygon(top, fill=p["heat"][lvl]))
    body.append(text(W - 32, 54, fmt_int(m["total365"]), font_family=SERIF, font_size=44, fill=p["gold"], text_anchor="end"))
    body.append(text(W - 32, 78, "contributions · last 53 weeks", font_family=SANS, font_size=14, fill=p["muted"], text_anchor="end"))
    return _doc(W, h, "3D contribution landscape", f"Isometric landscape of {m['total365']} contributions over 53 weeks.", body)


# --- Technology, languages, Innovio ----------------------------------------------------------

def _icon(svg_text: str, x: float, y: float, size: float, prefix: str) -> str:
    """Inline a vetted skill-icons SVG as a nested <svg>, namespacing its ids."""
    root = ET.fromstring(svg_text)
    inner = "".join(ET.tostring(ch, encoding="unicode") for ch in root)
    inner = inner.replace('xmlns:ns0="http://www.w3.org/2000/svg"', "").replace("ns0:", "")
    inner = re.sub(r'id="([^"]+)"', lambda mt: f'id="{prefix}{mt.group(1)}"', inner)
    inner = re.sub(r'url\(#([^)]+)\)', lambda mt: f'url(#{prefix}{mt.group(1)})', inner)
    return f'<svg x="{num(x)}" y="{num(y)}" width="{num(size)}" height="{num(size)}" viewBox="0 0 256 256">{inner}</svg>'


TECH_ROWS = [
    ("Backend", ["Java", "Spring", "ReactiveX", "PostgreSQL", "Redis", "Gradle"]),
    ("Clients", ["TypeScript", "React", "NextJS", "Swift", "Kotlin", "AndroidStudio"]),
    ("Delivery", ["Docker", "GithubActions", "Linux", "Nginx", "Git", "Idea"]),
]


def tech(m: dict, cid: str, mode: str, icon_dir: Path) -> str:
    p = CONCEPTS[cid][mode]
    variant = "Dark" if mode == "dark" else "Light"
    size, gap = 64, 18
    h = 72 + len(TECH_ROWS) * (size + 44) + 8
    body = [_card(p, W, h, rx=18)]
    body.append(text(28, 40, "Tech stack", font_family=_font(cid), font_size=20, font_weight=700, fill=p["text"]))
    body.append(text(W - 28, 40, "+ pgvector · R2DBC · Liquibase · Testcontainers · n8n", font_family=MONO, font_size=12.5,
                     fill=p["muted"], text_anchor="end"))
    for r_, (group, names) in enumerate(TECH_ROWS):
        y = 66 + r_ * (size + 44)
        body.append(text(28, y + size / 2 + 5, group.upper(), font_family=MONO, font_size=12.5, fill=p["muted"], letter_spacing="0.12em"))
        for i, n in enumerate(names):
            f = icon_dir / f"{n}-{variant}.svg"
            if not f.exists():
                f = icon_dir / f"{n}.svg"
            x = 150 + i * (size + gap + 32)
            body.append(_icon(f.read_text(), x, y, size, f"{n.lower()}{r_}{i}-"))
            label = {"NextJS": "Next.js", "GithubActions": "Actions", "AndroidStudio": "Android", "Idea": "IntelliJ",
                     "ReactiveX": "WebFlux"}.get(n, n)
            body.append(text(x + size / 2, y + size + 20, label, font_family=SANS, font_size=12.5, fill=p["muted"], text_anchor="middle"))
    return _doc(W, h, "Tech stack", "Technologies: " + ", ".join(n for _, ns in TECH_ROWS for n in ns), body)


def languages(m: dict, cid: str, mode: str) -> str:
    """Language bar without invented percentages: public repos hold too little code to measure."""
    p = CONCEPTS[cid][mode]
    langs = [("Java", p["c1"]), ("Kotlin", p["c2"]), ("Swift", p["c3"]), ("TypeScript", p["c1"]), ("SQL", p["c2"]), ("Python", p["c3"])]
    h = 132
    body = [_card(p, W, h, rx=18)]
    body.append(text(28, 38, "Languages", font_family=_font(cid), font_size=18, font_weight=700, fill=p["text"]))
    body.append(text(W - 28, 38, "used across engineering work · no usage % (private code)", font_family=MONO, font_size=12.5,
                     fill=p["muted"], text_anchor="end"))
    seg = (W - 56) / len(langs)
    body.insert(0, el("defs", [_grad("lang", [p["c1"], p["c2"], p["c3"]])]))
    body.append(rect(28, 60, W - 56, 6, rx=3, fill="url(#lang)"))  # decorative: equal widths would imply usage shares
    for i, (name, tone) in enumerate(langs):
        x = 28 + i * seg
        body.append(circle(x + 8, 100, 5, fill=tone))
        body.append(text(x + 20, 105, name, font_family=SANS, font_size=14, fill=p["text"]))
    return _doc(W, h, "Languages", "Languages used: " + ", ".join(n for n, _ in langs), body)


def innovio(m: dict, cid: str, mode: str) -> str:
    p = CONCEPTS[cid][mode]
    prods, org = m["profile"]["products"], m["profile"]["organization"]
    h = 250
    body = [el("defs", [_grad("hero", [p["c1"], p["c2"], p["c3"]])]), _card(p, W, h, rx=18)]
    body.append(rect(0.5, 0.5, W - 1, 6, rx=3, fill="url(#hero)"))
    body.append(text(28, 52, org["short_name"], font_family=_font(cid), font_size=30, font_weight=800, fill=p["text"]))
    body.append(text(28 + text_width(org["short_name"], 30, 800) * 1.18 + 18, 52, "Digital products & engineering",
                     font_family=SANS, font_size=15, fill=p["muted"]))
    tones = [p["c1"], p["c2"], p["c3"]]
    glyphs = {"market": "M3 7h14l-1.5 10h-11zM7 7V5a3 3 0 0 1 6 0v2",
              "family": "M7 6.5a2.5 2.5 0 1 0 0-.01zM14 8a2 2 0 1 0 0-.01zM2.5 17c0-3 2-5 4.5-5s4.5 2 4.5 5M11.5 13.2c.7-.7 1.5-1.2 2.5-1.2 2 0 3.5 1.8 3.5 5",
              "mobility": "M3 13l1.8-5.2A2 2 0 0 1 6.7 6.5h6.6a2 2 0 0 1 1.9 1.3L17 13v3H3zM3 13h14M6 16v1.5M14 16v1.5"}
    cw = (W - 56 - 28) / 3
    for i, prod in enumerate(prods):
        x, y = 28 + i * (cw + 14), 82
        tone = tones[i % 3]
        body.append(rect(x, y, cw, 140, rx=16, fill=p["bg"], stroke=tone, stroke_opacity="0.6"))
        body.append(circle(x + 40, y + 42, 22, fill=tone, opacity="0.16"))
        body.append(path(glyphs[prod["glyph"]], transform=f"translate({num(x + 28)} {num(y + 30)}) scale(1.2)",
                         stroke=tone, stroke_width=1.6, fill="none", stroke_linecap="round", stroke_linejoin="round"))
        body.append(text(x + 22, y + 98, prod["name"], font_family=_font(cid), font_size=24, font_weight=800, fill=p["text"]))
        body.append(text(x + 22, y + 122, prod["domain"], font_family=SANS, font_size=14, fill=p["muted"]))
    return _doc(W, h, "Innovio products", f"{org['name']}: " + ", ".join(f"{x['name']} ({x['domain']})" for x in prods), body)


# --- 3D post-processing ----------------------------------------------------------------------

def clean_3d(svg_text: str, crop: str = "0 70 1220 760") -> str:
    """Keep the 3D landscape and total; drop the public-only radar, language pie and star/fork counters."""
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    root = ET.fromstring(svg_text)
    ns = "{http://www.w3.org/2000/svg}"
    groups = [ch for ch in root if ch.tag == ns + "g"]
    for grp in groups:
        tr = grp.get("transform", "")
        if tr.startswith("translate(980") or tr.startswith("translate(40, 520"):
            root.remove(grp)
    last = [ch for ch in root if ch.tag == ns + "g"][-1]
    for node in list(last):
        content = "".join(node.itertext())
        if not re.search(r"contributions|\d{4}-\d{2}-\d{2}", content.strip()) or node.find(f".//{ns}path") is not None:
            last.remove(node)
    root.set("viewBox", crop)
    root.set("width", crop.split()[2])
    root.set("height", crop.split()[3])
    out = ET.tostring(root, encoding="unicode")
    title = '<title id="title">3D contribution landscape</title><desc id="desc">Generated by github-profile-3d-contrib from the public contribution calendar.</desc>'
    out = re.sub(r"(<svg[^>]*?)>", r'\1 role="img" aria-labelledby="title desc">' + title, out, count=1)
    return out


# --- Concept-specific compositions ------------------------------------------------------------

HALF = 436


def achievements_half(m: dict, cid: str, mode: str) -> str:
    """B: dense 2x2 official achievements card."""
    p = CONCEPTS[cid][mode]
    items = m["achievements"]["items"] if m["achievements"].get("available") else []
    order = {"gold": 0, "silver": 1, "bronze": 2, "default": 3}
    items = sorted(items, key=lambda i: order.get(i.get("tier_name") or "default", 3))
    h = 236
    body = [_card(p, HALF, h, rx=16)]
    body.append(text(22, 36, "GitHub achievements", font_family=SANS, font_size=18, font_weight=700, fill=p["c1"]))
    body.append(text(HALF - 22, 36, "official", font_family=MONO, font_size=12.5, fill=p["muted"], text_anchor="end"))
    cw, ch = (HALF - 44 - 10) / 2, 78
    for i, it in enumerate(items[:4]):
        x, y = 22 + (i % 2) * (cw + 10), 56 + (i // 2) * (ch + 10)
        tier = it.get("tier_name") or "default"
        tone = p["gold"] if tier == "gold" else [p["c1"], p["c2"], p["c3"]][i % 3]
        body.append(rect(x, y, cw, ch, rx=12, fill=p["bg"], stroke=tone, stroke_opacity="0.9" if tier == "gold" else "0.35"))
        body += _cup(p, x + 30, y + 40, 0.55, tone)
        body.append(text(x + 58, y + 34, it["name"], font_family=SANS, font_size=14 if len(it["name"]) < 15 else 12, font_weight=700, fill=p["text"]))
        lab = {"gold": "GOLD", "silver": "SILVER", "bronze": "BRONZE"}.get(tier, "UNLOCKED") + (f" ×{it['tier']}" if it.get("tier", 1) > 1 else "")
        body.append(text(x + 58, y + 54, lab, font_family=MONO, font_size=12, fill=tone if tier != "default" else p["muted"]))
    return _doc(HALF, h, "Official GitHub achievements", ", ".join(i["name"] for i in items), body)


def trophies_half(m: dict, cid: str, mode: str) -> str:
    p = CONCEPTS[cid][mode]
    s, c = m["streaks"], m["consistency"]
    data = [("Contributions", m["lifetime"], [500, 1000, 2500, 5000]), ("Longest streak", s["longest"], [7, 14, 30, 60]),
            ("Active days", c["active_days"], [30, 60, 120, 200]), ("Active years", m["active_years"], [2, 4, 6, 8]),
            ("Last 365 days", m["total365"], [250, 1000, 2500, 5000]), ("Followers", m["public_totals"]["followers"], [10, 50, 100, 500])]
    h = 236
    body = [_card(p, HALF, h, rx=16)]
    body.append(text(22, 36, "Trophies", font_family=SANS, font_size=18, font_weight=700, fill=p["c3"]))
    body.append(text(HALF - 22, 36, "custom · not GitHub badges", font_family=MONO, font_size=12.5, fill=p["muted"], text_anchor="end"))
    tones = [p["c1"], p["c2"], p["c3"], p["gold"]]
    cw = (HALF - 44) / 3
    for i, (name, value, th) in enumerate(data):
        level = sum(1 for t in th if value >= t)
        x, y = 22 + (i % 3) * cw, 60 + (i // 3) * 86
        tone = tones[level - 1] if level else p["line"]
        body += _cup(p, x + 24, y + 30, 0.6, tone)
        body.append(text(x + 46, y + 26, fmt_int(value), font_family=SANS, font_size=17, font_weight=800, fill=p["text"]))
        body.append(text(x + 46, y + 44, name, font_family=SANS, font_size=11.5, fill=p["muted"]))
        body.append(text(x + 46, y + 62, "★" * level + "☆" * (4 - level), font_family=SANS, font_size=11.5, fill=tone if level else p["muted"]))
    return _doc(HALF, h, "Custom trophies", "Custom trophies from contribution data", body)


def tech_dense(m: dict, cid: str, mode: str, icon_dir: Path) -> str:
    """B: skill-icons wall, two rows of nine, no group labels."""
    p = CONCEPTS[cid][mode]
    variant = "Dark" if mode == "dark" else "Light"
    names = [n for _, ns in TECH_ROWS for n in ns]
    size, per = 72, 9
    gap = (W - 48 - per * size) / (per - 1)
    h = 48 + 2 * (size + 16) + 20
    body = [_card(p, W, h, rx=16)]
    for i, n in enumerate(names):
        f = icon_dir / f"{n}-{variant}.svg"
        f = f if f.exists() else icon_dir / f"{n}.svg"
        x, y = 24 + (i % per) * (size + gap), 28 + (i // per) * (size + 16)
        body.append(_icon(f.read_text(), x, y, size, f"d{i}-"))
    body.append(text(W / 2, h - 18, "+ pgvector · R2DBC · Liquibase · Testcontainers · n8n · AI-assisted engineering",
                     font_family=MONO, font_size=12.5, fill=p["muted"], text_anchor="middle"))
    return _doc(W, h, "Tech stack", "Technologies: " + ", ".join(names), body)


def numbers(m: dict, cid: str, mode: str) -> str:
    """C: one editorial statement card with four large serif figures."""
    p = CONCEPTS[cid][mode]
    s, ytd = m["streaks"], m["ytd"]
    figs = [(fmt_int(m["lifetime"]), "contributions", f"since {m['first_year']}"),
            (fmt_int(ytd["current"]), f"in {ytd['year']}", "year to date"),
            (str(s["current"]), "day streak", "current"),
            (str(s["longest"]), "day streak", "longest")]
    h = 200
    body = [el("defs", [_grad("hero", [p["c1"], p["c2"]])]), _card(p, W, h, rx=18)]
    body.append(text(32, 44, "By the numbers", font_family=SERIF, font_size=20, fill=p["muted"]))
    cw = (W - 64) / 4
    for i, (v, lab, sub) in enumerate(figs):
        x = 32 + i * cw
        if i:
            body.append(line(x - 14, 70, x - 14, 170, stroke=p["line"]))
        body.append(text(x, 122, v, font_family=SERIF, font_size=50, fill=p["gold"] if i == 0 else p["text"]))
        body.append(text(x, 150, lab, font_family=SANS, font_size=15, fill=p["text"]))
        body.append(text(x, 172, sub, font_family=SANS, font_size=13, fill=p["muted"]))
    return _doc(W, h, "By the numbers", "; ".join(f"{v} {l} ({s})" for v, l, s in figs), body)


def achievements_line(m: dict, cid: str, mode: str) -> str:
    """C: the top official achievement as a statement, the rest as a quiet line."""
    p = CONCEPTS[cid][mode]
    items = m["achievements"]["items"] if m["achievements"].get("available") else []
    order = {"gold": 0, "silver": 1, "bronze": 2, "default": 3}
    items = sorted(items, key=lambda i: order.get(i.get("tier_name") or "default", 3))
    h = 150
    body = [_card(p, W, h, rx=18)]
    if items:
        top = items[0]
        tier = (top.get("tier_name") or "default")
        body += _cup(p, 70, 74, 1.1, p["gold"])
        body.append(text(118, 66, top["name"], font_family=SERIF, font_size=36, fill=p["text"]))
        body.append(text(118 + text_width(top["name"], 36) * 1.02 + 16, 66, f"{tier.capitalize()} · official GitHub achievement",
                         font_family=SANS, font_size=14, fill=p["gold"]))
        if top.get("description"):
            body.append(text(118, 94, top["description"], font_family=SANS, font_size=15, fill=p["muted"]))
        others = " · ".join(i["name"] for i in items[1:])
        body.append(text(118, 124, f"Also unlocked: {others}", font_family=SANS, font_size=14, fill=p["muted"]))
    return _doc(W, h, "Official GitHub achievements", ", ".join(i["name"] for i in items), body)
