"""Identity header, executive overview and engineering analytics."""

from __future__ import annotations

import datetime as dt
import math

from .components import PAD, W, Ctx, css, frame, label, note, pill, pill_width, tile, unavailable
from .model import KINDS, MONTHS, fmt_date, fmt_int
from .svg import circle, document, el, g, line, num, path, rect, text, text_width

REDUCED = "@media (prefers-reduced-motion:reduce){.anim,.anim *{animation:none!important}}"


# --- Header ----------------------------------------------------------------------------------

def header(m: dict, ctx: Ctx) -> str:
    p = m["profile"]
    c = ctx.c
    h = 250
    anim_css = (
        "@keyframes flow{to{stroke-dashoffset:-24}}"
        "@keyframes pulse{0%,100%{opacity:.35}50%{opacity:1}}"
        "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}"
        ".flow{stroke-dasharray:4 8;animation:flow 1.6s linear infinite}"
        ".pulse{animation:pulse 3.2s ease-in-out infinite}"
        ".p2{animation-delay:-1.1s}.p3{animation-delay:-2.2s}"
        ".cursor{animation:blink 1.1s step-end infinite}"
        + REDUCED
    )
    parts = [
        el("defs", [
            el("linearGradient", [
                el("stop", None, offset="0", stop_color=c["accent"]),
                el("stop", None, offset="1", stop_color=c["accent_alt"]),
            ], id="edge", x1="0", y1="0", x2="1", y2="0"),
            el("pattern", [circle(1, 1, 1, fill=c["border"])], id="dots", width="16", height="16",
               patternUnits="userSpaceOnUse"),
        ]),
        rect(0.5, 0.5, W - 1, h - 1, rx=16, fill=c["surface"], stroke=c["border"]),
        rect(W - 330, 1, 329, h - 2, fill="url(#dots)", opacity="0.55"),
        rect(0.5, 0.5, W - 1, 3, rx=1.5, fill="url(#edge)"),
    ]
    login = m["login"]
    org = p["organization"]["short_name"]
    prompt = f"~/{login}"
    parts.append(text(PAD + 8, 58, prompt, class_="mono ac", font_size=13))
    parts.append(text(PAD + 8 + text_width(prompt, 13, mono=True) + 8, 58, f"@{login} · {org}", class_="mono sb", font_size=13))
    cursor_x = PAD + 8 + text_width(p["name"], 46, 600) + 10
    parts.append(text(PAD + 6, 116, p["name"], class_="tx b", font_size=46, letter_spacing="-0.02em"))
    parts.append(rect(cursor_x, 82, 4, 38, rx=1, fill=c["accent"], class_="anim cursor"))
    parts.append(text(PAD + 8, 150, p["headline"], class_="mu", font_size=18))
    parts.append(text(PAD + 8, 176, p["tagline"], class_="sb", font_size=14.5))
    x = PAD + 8
    for area in p["focus_areas"]:
        parts.append(pill(ctx, x, 200, area, tone="text", size=11))
        x += pill_width(area, 11) + 8

    # Conceptual system graph (decorative): clients -> services -> data.
    nodes = {
        "c1": (650, 70), "c2": (720, 70), "c3": (790, 70),
        "s1": (680, 130), "s2": (760, 130),
        "d1": (650, 190), "d2": (720, 190), "d3": (790, 190),
    }
    edges = [("c1", "s1"), ("c2", "s1"), ("c2", "s2"), ("c3", "s2"), ("s1", "s2"),
             ("s1", "d1"), ("s1", "d2"), ("s2", "d2"), ("s2", "d3")]
    graph = []
    for a, b in edges:
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        graph.append(line(x1, y1, x2, y2, stroke=c["border"], stroke_width=1.4))
        graph.append(line(x1, y1, x2, y2, stroke="url(#edge)", stroke_width=1.6, class_="flow", opacity="0.9"))
    for i, (key, (nx, ny)) in enumerate(sorted(nodes.items())):
        tone = c["accent_alt"] if key.startswith("s") else c["accent"]
        size = 18 if key.startswith("s") else 14
        graph.append(rect(nx - size / 2, ny - size / 2, size, size, rx=4, fill=c["surface"], stroke=tone, stroke_width=1.6))
        graph.append(rect(nx - 3, ny - 3, 6, 6, rx=1.5, fill=tone, class_=f"pulse p{i % 3 + 1}"))
    parts.append(g(graph, class_="anim"))
    desc = f"{p['name']} (@{login}). {p['headline']}. {p['tagline']} Focus: {', '.join(p['focus_areas'])}."
    return document(W, h, f"{p['name']} — engineering profile", desc, parts, css(ctx, anim_css))


# --- Executive overview ----------------------------------------------------------------------

def overview(m: dict, ctx: Ctx) -> str:
    """Headline numbers. Each number appears once; small public counts are left out rather than shown.

    ``profile.overview.public_minimum`` (default 1) is the smallest public count worth a tile: a profile with
    few public pull requests reads better without a tile that says "1".
    """
    pt = m["public_totals"]
    as_of = m["as_of"]
    first = m["years"][0][0] if m["years"] else as_of.year
    start365 = m["last365"][0][0]
    streaks = m["streaks"]
    current_since = (f"since {fmt_date(dt.date.fromisoformat(streaks['current_start']), False)}"
                     if streaks["current"] else "no active streak")
    minimum = max(1, int(m["profile"].get("overview", {}).get("public_minimum", 1)))
    contributions = [
        ("Last 12 months", fmt_int(m["total365"]), f"since {fmt_date(start365)}", "ROLLING"),
        ("All time", fmt_int(m["lifetime"]), f"since {first}", "LIFETIME"),
        ("Longest streak", f"{streaks['longest']} d", "consecutive active days", "BEST"),
        ("Current streak", f"{streaks['current']} d", current_since, "NOW"),
    ]
    public_candidates = [
        ("Pull requests opened", pt["pull_requests_opened"], "authored, public", "LIFETIME"),
        ("Pull requests merged", pt["pull_requests_merged"], "authored, public", "LIFETIME"),
        ("Pull requests reviewed", pt["pull_requests_reviewed"], "others' PRs, public", "LIFETIME"),
        ("Issues opened", pt["issues_opened"], "authored, public", "LIFETIME"),
        ("Public repositories", pt["public_repositories"], "owned", "NOW"),
        ("Stars received", pt["stars"], "on owned public repos", "NOW"),
        ("Followers", pt["followers"], "GitHub followers", "NOW"),
        ("Open source", pt["open_source_repositories"], "external repos contributed to", "LIFETIME"),
    ]
    public = [(t, fmt_int(v), sub, scope) for t, v, sub, scope in public_candidates if v >= minimum]
    rows = [("Contributions · private work included as anonymous counts", contributions)]
    for i in range(0, len(public), 4):
        rows.append(("Public activity & footprint" if i == 0 else "", public[i:i + 4]))
    tw, th, gap = (W - 2 * PAD - 3 * 12) / 4, 96, 12
    h = 64 + sum((28 if heading else 0) + th + 18 for heading, _ in rows) + 30
    parts = frame(ctx, h, "At a glance", f"GitHub data as of {fmt_date(as_of)}")
    y = 64
    for heading, tiles in rows:
        if heading:
            parts.append(label(PAD, y + 18, heading))
            y += 28
        for i, (t, v, sub, scope) in enumerate(tiles):
            parts.append(tile(ctx, PAD + i * (tw + gap), y, tw, th, t, v, sub, scope))
        y += th + 18
    parts.append(note(h - 16, "Streaks count consecutive UTC days with at least one contribution. "
                              "Private work appears only as anonymous daily counts."))
    shown = "; ".join(f"{t.lower()} {v}" for t, v, _, _ in public) or "not shown"
    desc = (f"Last 12 months {m['total365']} contributions, {m['lifetime']} all time since {first}, "
            f"longest streak {streaks['longest']} days, current streak {streaks['current']} days. Public counts: {shown}.")
    return document(W, h, "At a glance", desc, parts, css(ctx))


# --- Engineering analytics -------------------------------------------------------------------

def engineering(m: dict, ctx: Ctx) -> str:
    c = ctx.c
    h = 470
    parts = frame(ctx, h, "Engineering analytics", "Typed activity: public repositories only")
    # Contribution type breakdown (last 365 days).
    br = m["breakdown"]
    segments = [("commits", "Commits", c["accent"]), ("pull_requests", "Pull requests", c["accent_alt"]),
                ("reviews", "Code reviews", c["positive"]), ("issues", "Issues", c["muted"]),
                ("undisclosed", "Private / type not disclosed", c["heat"][1])]
    total = sum(br.values())
    parts.append(label(PAD, 84, "Contribution types · last 365 days"))
    parts.append(text(W - PAD, 84, f"{fmt_int(total)} total", class_="mono mu", font_size=11, text_anchor="end"))
    bx, by, bw, bh = PAD, 96, W - 2 * PAD, 16
    parts.append(rect(bx, by, bw, bh, rx=8, fill=c["heat"][0]))
    if total:
        widths = [(k, max(br[k] / total * bw, 4.0) if br[k] else 0.0, col) for k, _, col in segments]
        scale = bw / sum(w for _, w, _ in widths)
        x = bx
        clip = el("clipPath", [rect(bx, by, bw, bh, rx=8)], id="bar")
        bars = []
        for _, w, col in widths:
            if w:
                bars.append(rect(x, by, w * scale, bh, fill=col))
                x += w * scale
        parts.append(el("defs", [clip]))
        parts.append(g(bars, clip_path="url(#bar)"))
    lx = PAD
    for key, name, col in segments:
        value = br[key]
        share = f" · {value / total * 100:.1f}%" if total and value else ""
        item = f"{name} {fmt_int(value)}{share}"
        parts.append(rect(lx, 128, 10, 10, rx=2, fill=col))
        parts.append(text(lx + 16, 137, item, class_="mu", font_size=11.5))
        lx += 16 + text_width(item, 11.5) + 22

    # Public activity matrix by month.
    by_month = m["public_by_month"]
    months = [k for k, _ in m["monthly"]]
    parts.append(label(PAD, 176, "Public activity by month"))
    gx, gy, row_h = PAD + 120, 196, 30
    col_w = (W - PAD - 70 - gx) / 12
    peak = max([v for kind in by_month.values() for v in kind.values()] + [20])
    for j, key in enumerate(months):
        parts.append(text(gx + j * col_w + col_w / 2, gy + 4 * row_h + 4, MONTHS[int(key[5:]) - 1], class_="sb",
                          font_size=10.5, text_anchor="middle"))
    for i, (kind, name) in enumerate(KINDS):
        cy = gy + i * row_h
        parts.append(text(PAD, cy + 4, name, class_="mu", font_size=12))
        parts.append(line(gx, cy, gx + 12 * col_w, cy, stroke=c["border"], stroke_dasharray="1 5"))
        row_total = 0
        for j, key in enumerate(months):
            v = by_month[kind][key]
            row_total += v
            cx = gx + j * col_w + col_w / 2
            if v:
                parts.append(circle(cx, cy, 3.5 + 7 * math.sqrt(v / peak), fill=segments[i][2], opacity="0.9"))
            else:
                parts.append(circle(cx, cy, 1.6, fill=c["border"]))
        parts.append(text(W - PAD, cy + 4, fmt_int(row_total), class_="mono tx", font_size=12, text_anchor="end"))
    parts.append(text(W - PAD, gy - 18, "12-mo total", class_="sb", font_size=10.5, text_anchor="end"))

    # Languages / open source.
    ly = 352
    parts.append(label(PAD, ly, "Public repository languages"))
    langs = m["languages"]["items"]
    if langs:
        total_bytes = sum(x["bytes"] for x in langs) or 1
        x = PAD
        for item in langs[:6]:
            share = item["bytes"] / total_bytes
            entry = f"{item['name']} {share * 100:.0f}%"
            parts.append(rect(x, ly + 14, 10, 10, rx=2, fill=item["color"]))
            parts.append(text(x + 16, ly + 23, entry, class_="mu", font_size=12))
            x += 16 + text_width(entry, 12) + 22
        parts.append(note(ly + 46, "Share of bytes in owned public, non-fork repositories. Not a measure of proficiency."))
    else:
        parts.append(unavailable(ctx, PAD, ly + 12, W - 2 * PAD, 56, "Not enough public source code to report",
                                 "Language share is computed from owned public non-fork repositories (this profile repository is excluded)."))
    parts.append(note(h - 14, "Bubble area ∝ monthly count. Private-repository activity is excluded here because GitHub does not disclose its type."))
    desc = (f"Contribution type breakdown for the last 365 days ({total} total, {br['undisclosed']} private with undisclosed type) "
            f"and public activity by month.")
    return document(W, h, "Engineering analytics", desc, parts, css(ctx))
