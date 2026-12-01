"""Identity header, overview and public engineering activity."""

from __future__ import annotations

import math

from .components import (T_BODY, T_LABEL, T_LEAD, T_SMALL, T_TITLE, Ctx, finish, grid, head, label, note, tile,
                         wrap)
from .model import KINDS, fmt_date, fmt_int
from .svg import circle, document, el, g, line, rect, text, text_width

REDUCED = "@media (prefers-reduced-motion:reduce){.anim,.anim *{animation:none!important}}"


def _initials(name: str) -> str:
    parts = [p for p in name.split() if p]
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()


# --- Header ----------------------------------------------------------------------------------

def header(m: dict, ctx: Ctx) -> str:
    p, c, P = m["profile"], ctx.c, ctx.P
    org = p["organization"]["name"]
    defs = el("defs", [
        el("linearGradient", [el("stop", None, offset="0", stop_color=c["accent"]),
                              el("stop", None, offset="1", stop_color=c["accent_alt"])],
           id="edge", x1="0", y1="0", x2="1", y2="1"),
        el("pattern", [circle(1, 1, 1, fill=c["border"])], id="dots", width="18", height="18", patternUnits="userSpaceOnUse"),
    ])
    parts = [defs]
    mark = 64 if ctx.wide else 56
    mx, my = P, 36
    name_size = {"wide": 46, "medium": 40, "narrow": 34}[ctx.layout]
    if ctx.narrow:
        tx, name_y = P, my + mark + 48
    else:
        tx, name_y = P + mark + 22, my + 52
    if ctx.wide:
        parts.append(rect(ctx.W - 300, 1, 299, 10, fill="none"))
    # Monogram mark: initials in a gradient-stroked square (a personal mark, not a product logo).
    parts.append(rect(mx, my, mark, mark, rx=16, fill=c["surface_alt"], stroke="url(#edge)", stroke_width=2))
    parts.append(text(mx + mark / 2, my + mark / 2 + 9, _initials(p["name"]), class_="mono b", fill=c["text"],
                      font_size=mark * 0.38, text_anchor="middle", letter_spacing="0.04em"))
    handle = f"@{m['login']}"
    if ctx.narrow:
        parts.append(text(mx + mark + 16, my + 26, handle, class_="mono ac", font_size=T_BODY))
        parts.append(text(mx + mark + 16, my + 48, org, class_="mu", font_size=T_SMALL))
    else:
        parts.append(text(tx, my + 4, f"{handle}  ·  {org}", class_="mono mu", font_size=T_SMALL))
    parts.append(text(tx, name_y, p["name"], class_="tx b", font_size=name_size, letter_spacing="-0.02em"))
    y = name_y + 30
    text_w = (ctx.W - P - tx) - (300 if ctx.wide else 0)
    for ln in wrap(p["headline"], text_w, T_LEAD + 2):
        parts.append(text(tx, y, ln, class_="mu", font_size=T_LEAD + 2))
        y += 24
    for ln in wrap(p["tagline"], text_w, T_BODY):
        parts.append(text(tx, y, ln, class_="sb", font_size=T_BODY))
        y += 22
    # Focus areas as a quiet list, not badges.
    y += 18
    parts.append(line(P, y - 8, ctx.W - P, y - 8, stroke=c["border"]))
    cols = ctx.columns(4, 2, 1)
    for i, x, w in grid(ctx, len(p["focus_areas"]), cols, gap=16):
        yy = y + 16 + (i // cols) * 26
        parts.append(rect(x, yy - 9, 6, 6, rx=1.5, fill=c["accent"] if i % 2 == 0 else c["accent_alt"]))
        parts.append(text(x + 14, yy - 2, p["focus_areas"][i], class_="tx", font_size=T_SMALL))
    h = y + 16 + math.ceil(len(p["focus_areas"]) / cols) * 26 + 8
    extra = ""
    if ctx.wide:
        # Decorative system graph; gentle flow animation, disabled under reduced motion.
        extra = ("@keyframes flow{to{stroke-dashoffset:-24}}.flow{stroke-dasharray:4 8;animation:flow 2.4s linear infinite}"
                 + REDUCED)
        nodes = {"c1": (660, 46), "c2": (736, 46), "c3": (812, 46), "s1": (698, 92), "s2": (774, 92),
                 "d1": (660, 138), "d2": (736, 138), "d3": (812, 138)}
        edges = [("c1", "s1"), ("c2", "s1"), ("c2", "s2"), ("c3", "s2"), ("s1", "s2"),
                 ("s1", "d1"), ("s1", "d2"), ("s2", "d2"), ("s2", "d3")]
        graph = [rect(624, 24, 232, 138, fill="url(#dots)", opacity="0.6")]
        for a_, b_ in edges:
            (x1, y1), (x2, y2) = nodes[a_], nodes[b_]
            graph.append(line(x1, y1, x2, y2, stroke=c["border"], stroke_width=1.4))
            graph.append(line(x1, y1, x2, y2, stroke="url(#edge)", stroke_width=1.6, class_="flow"))
        for key, (nx, ny) in sorted(nodes.items()):
            tone = c["accent_alt"] if key.startswith("s") else c["accent"]
            size = 18 if key.startswith("s") else 14
            graph.append(rect(nx - size / 2, ny - size / 2, size, size, rx=4, fill=c["surface"], stroke=tone, stroke_width=1.6))
            graph.append(rect(nx - 3, ny - 3, 6, 6, rx=1.5, fill=tone))
        parts.append(g(graph, class_="anim"))
    parts.insert(1, rect(0.5, 0.5, ctx.W - 1, 4, rx=2, fill="url(#edge)"))
    desc = f"{p['name']} (@{m['login']}). {p['headline']}. {p['tagline']} Focus: {', '.join(p['focus_areas'])}."
    return finish(ctx, h, f"{p['name']}: engineering profile", desc, parts, extra)


# --- Overview --------------------------------------------------------------------------------

def overview(m: dict, ctx: Ctx) -> str:
    pt, as_of, ytd = m["public_totals"], m["as_of"], m["ytd"]
    years = dict(m["years"])
    first = m["years"][0][0] if m["years"] else as_of.year
    parts, y = head(ctx, "Overview", f"GitHub data as of {fmt_date(as_of)} (UTC)")
    parts.append(label(ctx.P, y + 10, "All contributions"))
    nt, y = note(ctx, y + 32, "Public and anonymous private activity, as counted on the GitHub contribution calendar.")
    parts.append(nt)
    y += 16
    tiles = [
        ("Lifetime", fmt_int(m["lifetime"]), f"{first} – {as_of.year}"),
        (f"{as_of.year} so far", fmt_int(ytd["current"]), f"Jan 1 – {fmt_date(as_of, False)}"),
        ("Last 365 days", fmt_int(m["total365"]), "rolling window"),
        ("Active days", fmt_int(m["consistency"]["active_days"]), "in the last 365"),
    ]
    cols = ctx.columns(4, 2, 2)
    th = 112
    for i, x, w in grid(ctx, 4, cols):
        t, v, sub = tiles[i]
        parts.append(tile(ctx, x, y + (i // cols) * (th + 12), w, th, t, v, sub))
    y += math.ceil(4 / cols) * (th + 12) + 22
    parts.append(label(ctx.P, y, "Public repositories · all time"))
    facts = [
        (pt["pull_requests_opened"], "pull requests opened"),
        (pt["pull_requests_merged"], "pull requests merged"),
        (pt["pull_requests_reviewed"], "pull requests reviewed"),
        (pt["issues_opened"], "issues opened"),
        (pt["public_repositories"], "public repository" if pt["public_repositories"] == 1 else "public repositories"),
        (pt["followers"], "follower" if pt["followers"] == 1 else "followers"),
    ]
    cols = ctx.columns(3, 3, 2)
    y += 16
    cell_w = (ctx.inner - 16 * (cols - 1)) / cols
    row_h = 54 + 17 * max(len(wrap(lab, cell_w, T_SMALL)[:2]) - 1 for _, lab in facts) + 8
    for i, x, w in grid(ctx, len(facts), cols, gap=16):
        yy = y + (i // cols) * row_h
        v, lab = facts[i]
        parts.append(text(x, yy + 26, fmt_int(v), class_="tx b", font_size=22))
        for j, ln in enumerate(wrap(lab, w, T_SMALL)[:2]):
            parts.append(text(x, yy + 46 + j * 17, ln, class_="sb", font_size=T_SMALL))
    y += math.ceil(len(facts) / cols) * row_h + 16
    nt, y = note(ctx, y, "Most engineering work happens in private repositories, which GitHub exposes only as "
                         "anonymous daily counts. Pull requests and reviews there are therefore not counted above.")
    parts.append(nt)
    desc = (f"All contributions: {m['lifetime']} lifetime, {ytd['current']} in {as_of.year} so far, {m['total365']} in "
            f"the last 365 days. Public repositories only: {pt['pull_requests_opened']} pull requests opened, "
            f"{pt['pull_requests_merged']} merged.")
    return finish(ctx, y + 26, "Overview", desc, parts)


# --- Public engineering activity -------------------------------------------------------------

def engineering(m: dict, ctx: Ctx) -> str:
    c, br, pt = ctx.c, m["breakdown"], m["public_totals"]
    parts, y = head(ctx, "Engineering activity", "Typed activity is available for public repositories only")
    segments = [("commits", "Commits", c["accent"]), ("pull_requests", "Pull requests", c["accent_alt"]),
                ("reviews", "Code reviews", c["positive"]), ("issues", "Issues", c["tier_gold"]),
                ("undisclosed", "Private, type undisclosed", c["subtle"])]
    total = sum(br.values())
    parts.append(label(ctx.P, y + 10, "Composition · last 365 days"))
    bx, by, bw, bh = ctx.P, y + 26, ctx.inner, 16
    parts.append(el("defs", [el("clipPath", [rect(bx, by, bw, bh, rx=8)], id="bar")]))
    parts.append(rect(bx, by, bw, bh, rx=8, fill=c["heat"][0]))
    if total:
        widths = [(max(br[k] / total * bw, 4.0) if br[k] else 0.0, col) for k, _, col in segments]
        scale, x, bars = bw / sum(w for w, _ in widths), bx, []
        for w, col in widths:
            if w:
                bars.append(rect(x, by, w * scale, bh, fill=col))
                x += w * scale
        parts.append(g(bars, clip_path="url(#bar)"))
    y = by + bh + 30
    cols = ctx.columns(3, 2, 1)
    for i, x, w in grid(ctx, len(segments), cols, gap=16):
        key, name, col = segments[i]
        share = f" · {br[key] / total * 100:.1f}%" if total and br[key] else ""
        yy = y + (i // cols) * 26
        parts.append(rect(x, yy - 11, 12, 12, rx=3, fill=col))
        parts.append(text(x + 20, yy, f"{name}: {fmt_int(br[key])}{share}", class_="mu", font_size=T_SMALL))
    y += math.ceil(len(segments) / cols) * 26 + 18

    # Public activity table: counts are text, so nothing depends on colour or bubble size.
    lifetime_commits = sum(int(v.get("commits", 0)) for v in m.get("public_activity", {}).values())
    rows = [("Commits", sum(m["public_by_month"]["commits"].values()), lifetime_commits),
            ("Pull requests opened", sum(m["public_by_month"]["pull_requests"].values()), pt["pull_requests_opened"]),
            ("Pull requests reviewed", sum(m["public_by_month"]["reviews"].values()), pt["pull_requests_reviewed"]),
            ("Issues opened", sum(m["public_by_month"]["issues"].values()), pt["issues_opened"]),
            ("External repositories", None, pt["open_source_repositories"])]
    col2, col3 = ctx.W - ctx.P - (130 if not ctx.narrow else 92), ctx.W - ctx.P
    parts.append(label(ctx.P, y, "Public repositories"))
    if ctx.narrow:
        y += 26
    parts.append(text(col2, y, "12 months", class_="sb", font_size=T_SMALL, text_anchor="end"))
    parts.append(text(col3, y, "all time", class_="sb", font_size=T_SMALL, text_anchor="end"))
    y += 12
    for name, last12, lifetime in rows:
        parts.append(line(ctx.P, y, ctx.W - ctx.P, y, stroke=c["border"]))
        y += 26
        parts.append(text(ctx.P, y, name, class_="tx", font_size=T_BODY))
        parts.append(text(col2, y, "—" if last12 is None else fmt_int(last12), class_="mono mu", font_size=T_BODY, text_anchor="end"))
        parts.append(text(col3, y, fmt_int(lifetime), class_="mono tx", font_size=T_BODY, text_anchor="end"))
        y += 12
    parts.append(line(ctx.P, y, ctx.W - ctx.P, y, stroke=c["border"]))
    langs = m["languages"]["items"]
    if langs:
        total_bytes = sum(x["bytes"] for x in langs) or 1
        summary = ", ".join(f"{i['name']} {i['bytes'] / total_bytes * 100:.0f}%" for i in langs[:5])
        nt, y = note(ctx, y + 30, f"Languages in owned public repositories: {summary}. Not a measure of proficiency.")
    else:
        nt, y = note(ctx, y + 30, "Languages: not enough public source code to report (this profile repository is excluded).")
    parts.append(nt)
    desc = (f"Last 365 days: {total} contributions, of which {br['undisclosed']} are private with undisclosed type. "
            f"Public repositories: {pt['pull_requests_opened']} pull requests opened, {pt['pull_requests_reviewed']} reviewed.")
    return finish(ctx, y + 26, "Engineering activity", desc, parts)
