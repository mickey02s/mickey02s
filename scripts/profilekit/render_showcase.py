"""Achievements, technology ecosystem, products and conceptual architecture."""

from __future__ import annotations

import math

from .components import (T_BODY, T_LABEL, T_LEAD, T_SMALL, T_TITLE, Ctx, bar_track, brand_icon, finish, glyph, grid,
                         head, label, note, wrap)
from .model import fmt_int
from .svg import g, line, polygon, rect, text, text_width

REDUCED = "@media (prefers-reduced-motion:reduce){.anim,.anim *{animation:none!important}}"
TIER_TONE = {"gold": "tier_gold", "silver": "tier_silver", "bronze": "tier_bronze", "default": "accent"}


def _tier(item: dict) -> str:
    name = item.get("tier_name") or item.get("tier_color") or "default"
    return name if name in TIER_TONE else "default"


# --- Achievements ----------------------------------------------------------------------------

def achievements(m: dict, ctx: Ctx) -> str:
    c, P = ctx.c, ctx.P
    ach = m["achievements"]
    items = list(ach["items"]) if ach.get("available") else []
    parts, y = head(ctx, "Achievements", "Official GitHub achievements, then custom portfolio milestones")
    parts.append(label(P, y + 10, "Official · issued by GitHub"))
    y += 26
    if items:
        order = {"gold": 0, "silver": 1, "bronze": 2, "default": 3}
        items.sort(key=lambda i: (order[_tier(i)], -i["tier"]))
        hero, rest = items[0], items[1:]
        tier, tone = _tier(hero), TIER_TONE[_tier(hero)]
        hero_w = ctx.inner * 0.5 if ctx.wide else ctx.inner
        hero_lines = wrap(hero.get("description", ""), hero_w - 40, T_BODY)
        hero_h = 132 + 22 * len(hero_lines)
        parts.append(rect(P, y, hero_w, hero_h, rx=14, fill=c["surface_alt"], stroke=c[tone], stroke_width=1.5))
        tier_txt = f"{tier.upper()} TIER" if tier != "default" else (f"TIER x{hero['tier']}" if hero["tier"] > 1 else "UNLOCKED")
        parts.append(text(P + 20, y + 32, tier_txt, class_="mono b", fill=c[tone], font_size=T_SMALL, letter_spacing="0.08em"))
        parts.append(text(P + 20, y + 72, hero["name"], class_="tx b", font_size=32, letter_spacing="-0.01em"))
        for i, ln in enumerate(hero_lines):
            parts.append(text(P + 20, y + 102 + i * 22, ln, class_="mu", font_size=T_BODY))
        parts.append(text(P + 20, y + hero_h - 20, "Shown on github.com/" + m["login"], class_="sb", font_size=T_SMALL))
        if ctx.wide:
            lx, lw, ly = P + hero_w + 24, ctx.inner - hero_w - 24, y
        else:
            lx, lw, ly = P, ctx.inner, y + hero_h + 16
        row_h = 62 if ctx.wide else 80
        for i, item in enumerate(rest):
            yy = ly + i * row_h
            tname = _tier(item)
            parts.append(text(lx, yy + 22, item["name"], class_="tx b", font_size=T_LEAD))
            badge = "Unlocked" if tname == "default" else tname.capitalize() + (f" · x{item['tier']}" if item["tier"] > 1 else "")
            parts.append(text(lx + lw, yy + 22, badge, class_="mono", fill=c["muted" if tname == "default" else TIER_TONE[tname]],
                              font_size=T_SMALL, text_anchor="end"))
            desc = item.get("description", "")
            for j, ln in enumerate(wrap(desc, lw, T_SMALL)[:2] if desc else []):
                parts.append(text(lx, yy + 44 + j * 18, ln, class_="sb", font_size=T_SMALL))
            parts.append(line(lx, yy + row_h - 4, lx + lw, yy + row_h - 4, stroke=c["border"]))
        y = max(y + hero_h, ly + len(rest) * row_h) + 12 if ctx.wide else ly + len(rest) * row_h + 6
        nt, y = note(ctx, y + 8, "Tiers and descriptions are read from the public profile. GitHub does not publish tier "
                                 "thresholds, and achievements can include private work, so no count is inferred from a tier.")
        parts.append(nt)
    else:
        nt, y = note(ctx, y + 10, "Unavailable: achievements could not be read from the public profile at refresh time.")
        parts.append(nt)
    y += 40
    parts.append(label(P, y, "Custom milestones"))
    y += 18
    ms = m["milestones"]
    cols = ctx.columns(4, 2, 1)
    mh = 112
    for i, x, w in grid(ctx, len(ms), cols):
        item = ms[i]
        yy = y + (i // cols) * (mh + 12)
        parts.append(rect(x, yy, w, mh, rx=12, fill=c["surface_alt"], stroke=c["border"]))
        parts.append(text(x + 16, yy + 26, item["label"], class_="mu", font_size=T_BODY))
        parts.append(text(x + 16, yy + 58, fmt_int(item["current"]), class_="tx b", font_size=26))
        parts.append(text(x + 22 + text_width(fmt_int(item["current"]), 26, 600), yy + 58, item["unit"], class_="sb", font_size=T_SMALL))
        parts.append(bar_track(ctx, x + 16, yy + 74, w - 32, 6, item["progress"]))
        nxt = f"next milestone {fmt_int(item['next'])}" if item["next"] else "all milestones reached"
        parts.append(text(x + 16, yy + 100, nxt, class_="sb", font_size=T_SMALL))
    y += math.ceil(len(ms) / cols) * (mh + 12) + 10
    nt, y = note(ctx, y, "Milestones are fixed thresholds over the contribution data on this page. They are not GitHub badges.")
    parts.append(nt)
    names = ", ".join(f"{i['name']} ({_tier(i)})" for i in items) or "unavailable"
    desc = f"Official GitHub achievements: {names}. Custom milestones computed from contribution data."
    return finish(ctx, y + 26, "Achievements", desc, parts)


# --- Technology ecosystem --------------------------------------------------------------------

def technologies(m: dict, ctx: Ctx) -> str:
    c, P = ctx.c, ctx.P
    groups = m["profile"]["stack"]
    parts, y = head(ctx, "Technology", "Technologies and practices used in engineering work")
    cols = ctx.columns(5, 2, 1)
    gap = 12
    cw = (ctx.inner - gap * (cols - 1)) / cols
    item_cols = 2 if ctx.narrow else 1
    iw = (cw - 28 - 10 * (item_cols - 1)) / item_cols
    layouts = []
    for grp in groups:
        rows = []
        for item in grp["items"]:
            rows.append((item, wrap(item["label"], iw - 28, T_SMALL)))
        heights = []
        for r in range(math.ceil(len(rows) / item_cols)):
            chunk = rows[r * item_cols:(r + 1) * item_cols]
            heights.append(max(len(lines) for _, lines in chunk) * 18 + 14)
        layouts.append((rows, heights))
    card_h = []
    for r in range(math.ceil(len(groups) / cols)):
        card_h.append(max(58 + sum(h) for _, h in layouts[r * cols:(r + 1) * cols]))
    for i, grp in enumerate(groups):
        r = i // cols
        x = P + (i % cols) * (cw + gap)
        yy = y + sum(card_h[:r]) + gap * r
        rows, heights = layouts[i]
        parts.append(rect(x, yy, cw, card_h[r], rx=12, fill=c["surface_alt"], stroke=c["border"]))
        parts.append(text(x + 14, yy + 28, grp["group"], class_="tx b", font_size=T_LEAD))
        iy = yy + 50
        for k, (item, lines) in enumerate(rows):
            ix = x + 14 + (k % item_cols) * (iw + 10)
            row_y = iy + sum(heights[:k // item_cols])
            if item.get("icon"):
                parts.append(brand_icon(ctx, item["icon"], ix, row_y, 18, tone="text"))
            else:
                parts.append(glyph(ctx, item["glyph"], ix, row_y, 18, tone="accent"))
            for j, ln in enumerate(lines):
                parts.append(text(ix + 28, row_y + 14 + j * 18, ln, class_="mu", font_size=T_SMALL))
    y += sum(card_h) + gap * (len(card_h) - 1) + 28
    nt, y = note(ctx, y, "Listed as capabilities used in practice, not as ratings of expertise. Brand marks: Simple Icons "
                         "(CC0); trademarks belong to their owners. Line icons are original.")
    parts.append(nt)
    desc = "Technology: " + "; ".join(f"{g_['group']}: {', '.join(i['label'] for i in g_['items'])}" for g_ in groups) + "."
    return finish(ctx, y + 26, "Technology ecosystem", desc, parts)


# --- Products --------------------------------------------------------------------------------

PRODUCT_GLYPHS = {
    "market": "M3 7h14l-1.5 10h-11zM7 7V5a3 3 0 0 1 6 0v2",
    "family": "M7 6.5a2.5 2.5 0 1 0 0-.01zM14 8a2 2 0 1 0 0-.01zM2.5 17c0-3 2-5 4.5-5s4.5 2 4.5 5M11.5 13.2c.7-.7 1.5-1.2 2.5-1.2 2 0 3.5 1.8 3.5 5",
    "mobility": "M3 13l1.8-5.2A2 2 0 0 1 6.7 6.5h6.6a2 2 0 0 1 1.9 1.3L17 13v3H3zM3 13h14M6 16v1.5M14 16v1.5M6 10.5h.01M14 10.5h.01",
}


def products(m: dict, ctx: Ctx) -> str:
    from .svg import num, path
    c, P = ctx.c, ctx.P
    prods, org = m["profile"]["products"], m["profile"]["organization"]
    parts, y = head(ctx, "Products", f"Digital products built at {org['short_name']}")
    cols = ctx.columns(3, 1, 1)
    tones = ["accent", "accent_alt", "positive"]
    ch = 150 if cols == 3 else 96
    for i, x, w in grid(ctx, len(prods), cols):
        prod, tone = prods[i], tones[i % len(tones)]
        yy = y + (i // cols) * (ch + 12)
        parts.append(rect(x, yy, w, ch, rx=14, fill=c["surface_alt"], stroke=c["border"]))
        parts.append(rect(x, yy + 16, 3, ch - 32, rx=1.5, fill=c[tone]))
        ix, iy = x + 20, yy + 22
        parts.append(rect(ix, iy, 44, 44, rx=12, fill=c["surface"], stroke=c[tone], stroke_width=1.4))
        parts.append(path(PRODUCT_GLYPHS[prod["glyph"]], transform=f"translate({num(ix + 12)} {num(iy + 12)})",
                          stroke=c[tone], stroke_width=1.6, stroke_linecap="round", stroke_linejoin="round", fill="none"))
        if cols == 3:
            parts.append(text(x + 20, yy + 96, prod["name"], class_="tx b", font_size=22))
            parts.append(text(x + 20, yy + 122, prod["domain"], class_="mu", font_size=T_BODY))
        else:
            parts.append(text(x + 82, yy + 44, prod["name"], class_="tx b", font_size=22))
            parts.append(text(x + 82, yy + 68, prod["domain"], class_="mu", font_size=T_BODY))
    y += math.ceil(len(prods) / cols) * (ch + 12) + 16
    nt, y = note(ctx, y, f"Built at {org['name']}. Only approved one-line descriptions are shown; public links will be "
                         "added once published.")
    parts.append(nt)
    desc = "Products: " + "; ".join(f"{p['name']} ({p['domain']})" for p in prods) + f", built at {org['name']}."
    return finish(ctx, y + 26, "Products", desc, parts)


# --- Conceptual architecture -----------------------------------------------------------------

LAYERS = [
    ("Client applications", ["Web · React", "iOS · SwiftUI", "Android · Kotlin"], "accent"),
    ("API layer", ["REST · OpenAPI", "AuthN / AuthZ", "Edge · NGINX"], "accent"),
    ("Backend services", ["Reactive · WebFlux", "Domain · Java", "Async workflows"], "accent_alt"),
    ("Data", ["PostgreSQL · pgvector", "Redis", "Object storage"], "accent_alt"),
]
RAILS = [("Security", "shield", "positive", ["AuthN / AuthZ", "Secrets", "SAST", "SBOM", "Dependencies", "Policy gates"]),
         ("Observability", "pulse", "accent", ["Logs", "Metrics", "Traces", "Health", "Alerting", "Dashboards"])]
STAGES = ["Build", "Test", "Scan", "SBOM", "Review", "Release", "Deploy"]


def architecture(m: dict, ctx: Ctx) -> str:
    c, P = ctx.c, ctx.P
    extra = "@keyframes flow{to{stroke-dashoffset:-20}}.flow{stroke-dasharray:3 7;animation:flow 2s linear infinite}" + REDUCED
    parts, y = head(ctx, "Architecture", "Conceptual discipline map, not a production system")
    rails = ctx.wide
    rail_w = 112
    cx0 = P + (rail_w + 16 if rails else 0)
    cx1 = ctx.W - P - (rail_w + 16 if rails else 0)
    lh = 80 if not ctx.narrow else 70
    lgap = 22
    flows, layer_parts = [], []
    for i, (title, boxes, tone) in enumerate(LAYERS):
        ly = y + i * (lh + lgap)
        layer_parts.append(rect(cx0, ly, cx1 - cx0, lh, rx=12, fill=c["surface_alt"], stroke=c["border"]))
        layer_parts.append(text(cx0 + 14, ly + 24, title.upper(), class_="lb"))
        if ctx.narrow:
            layer_parts.append(text(cx0 + 14, ly + 50, " · ".join(b.split(" · ")[0] for b in boxes), class_="tx", font_size=T_SMALL))
            fx = (cx0 + cx1) / 2
            if i < len(LAYERS) - 1:
                flows.append(line(fx, ly + lh, fx, ly + lh + lgap, stroke=c[tone], stroke_width=1.6, class_="flow"))
            continue
        bw = (cx1 - cx0 - 28 - 20) / 3
        for j, name in enumerate(boxes):
            bx = cx0 + 14 + j * (bw + 10)
            layer_parts.append(rect(bx, ly + 36, bw, 32, rx=8, fill=c["surface"], stroke=c[tone]))
            layer_parts.append(text(bx + bw / 2, ly + 57, name, class_="tx", font_size=T_SMALL, text_anchor="middle"))
            if i < len(LAYERS) - 1:
                flows.append(line(bx + bw / 2, ly + 68, bx + bw / 2, ly + lh + lgap + 36, stroke=c[tone],
                                  stroke_width=1.4, class_="flow"))
    parts.append(g(flows, class_="anim"))
    parts += layer_parts
    bottom = y + 4 * lh + 3 * lgap
    if rails:
        for k, (title, icon_, tone, items) in enumerate(RAILS):
            x = P if k == 0 else ctx.W - P - rail_w
            parts.append(rect(x, y, rail_w, bottom - y, rx=12, fill=c["surface_alt"], stroke=c["border"]))
            parts.append(glyph(ctx, icon_, x + rail_w / 2 - 11, y + 18, 22, tone=tone))
            parts.append(text(x + rail_w / 2, y + 66, title, class_="tx b", font_size=T_BODY, text_anchor="middle"))
            for n, item in enumerate(items):
                parts.append(text(x + rail_w / 2, y + 100 + n * 26, item, class_="mu", font_size=T_SMALL, text_anchor="middle"))
        y = bottom + 30
    else:
        y = bottom + 16
        cols = ctx.columns(2, 2, 1)
        cards = []
        for k, x, w in grid(ctx, 2, cols):
            lines = wrap(" · ".join(RAILS[k][3]), w - 28, T_SMALL)
            cards.append((k, x, w, lines, 52 + 20 * len(lines)))
        row_h = max(cd[4] for cd in cards)
        for k, x, w, lines, hh in cards:
            title, icon_, tone, _ = RAILS[k]
            ry = y + (k // cols) * (row_h + 12)
            parts.append(rect(x, ry, w, row_h, rx=12, fill=c["surface_alt"], stroke=c["border"]))
            parts.append(glyph(ctx, icon_, x + 14, ry + 14, 18, tone=tone))
            parts.append(text(x + 42, ry + 29, title, class_="tx b", font_size=T_BODY))
            for n, ln in enumerate(lines):
                parts.append(text(x + 14, ry + 56 + n * 20, ln, class_="mu", font_size=T_SMALL))
        y += math.ceil(2 / cols) * (row_h + 12) + 18
    parts.append(label(P, y, "CI/CD · every change"))
    y += 14
    if ctx.narrow:
        lines = wrap(" → ".join(STAGES), ctx.inner, T_BODY)
        for n, ln in enumerate(lines):
            parts.append(text(P, y + 22 + n * 22, ln, class_="tx", font_size=T_BODY))
        y += 22 * len(lines) + 16
    else:
        sw = (ctx.inner - 6 * 6) / len(STAGES)
        for i, stage in enumerate(STAGES):
            sx = P + i * (sw + 6)
            pts = [(sx, y), (sx + sw - 10, y), (sx + sw, y + 18), (sx + sw - 10, y + 36), (sx, y + 36)]
            if i:
                pts.append((sx + 10, y + 18))
            security = stage in ("Scan", "SBOM")
            parts.append(polygon(pts, fill=c["surface_alt"], stroke=c["positive"] if security else c["border"]))
            parts.append(text(sx + sw / 2 + (4 if i else 0), y + 23, stage, class_="tx", font_size=T_SMALL, text_anchor="middle"))
        y += 52
    lines = wrap("Agent orchestration · Claude Code · n8n workflows · automated quality gates", ctx.inner - 60, T_SMALL)
    hh = 44 + 20 * len(lines)
    parts.append(rect(P, y, ctx.inner, hh, rx=12, fill=c["surface_alt"], stroke=c["accent_alt"], stroke_dasharray="5 4"))
    parts.append(glyph(ctx, "spark", P + 16, y + 14, 20, tone="accent_alt"))
    parts.append(text(P + 46, y + 30, "AI-assisted engineering", class_="tx b", font_size=T_BODY))
    for n, ln in enumerate(lines):
        parts.append(text(P + 46, y + 54 + n * 20, ln, class_="mu", font_size=T_SMALL))
    y += hh
    desc = ("Conceptual architecture map: client applications, API layer, backend services and data, with security and "
            "observability, a CI/CD pipeline and AI-assisted engineering. Not a depiction of a production system.")
    return finish(ctx, y + 24, "Engineering architecture (conceptual)", desc, parts, extra)
