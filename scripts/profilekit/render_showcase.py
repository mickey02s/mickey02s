"""Achievements, technology ecosystem, products and conceptual architecture."""

from __future__ import annotations

import math
from typing import List

from .components import PAD, W, Ctx, bar_track, css, frame, icon, label, note, pill, pill_width
from .model import fmt_int
from .svg import document, el, g, line, num, path, polygon, rect, text, text_width

REDUCED = "@media (prefers-reduced-motion:reduce){.anim,.anim *{animation:none!important}}"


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


# --- Products --------------------------------------------------------------------------------

def _wrap(value: str, size: float, width: float) -> List[str]:
    lines, current = [], ""
    for word in value.split():
        trial = f"{current} {word}".strip()
        if current and text_width(trial, size) > width:
            lines.append(current)
            current = word
        else:
            current = trial
    return lines + ([current] if current else [])


def _pill_rows(items: List[str], width: float, size: float = 10.5) -> List[tuple]:
    x, y, out = 0.0, 0, []
    for item in items:
        w = pill_width(item, size)
        if x and x + w > width:
            x, y = 0.0, y + 24
        out.append((x, y, item))
        x += w + 6
    return out


def products(m: dict, ctx: Ctx) -> str:
    """Featured work: one case-study card per product (summary, role, stack, status)."""
    c = ctx.c
    prods = m["profile"]["products"]
    org = m["profile"]["organization"]
    gap = 12
    cw = (W - 2 * PAD - gap * (len(prods) - 1)) / len(prods)
    inner = cw - 32
    summaries = [_wrap(p.get("summary", ""), 12.5, inner) for p in prods]
    roles = [_wrap(p.get("role", ""), 11.5, inner) for p in prods]
    stacks = [_pill_rows(p.get("stack", []), inner) for p in prods]
    sum_h = max(len(s) for s in summaries) * 18
    role_h = max(len(r) for r in roles) * 16
    role_block = role_h + 28 if role_h else 0
    stack_h = max(((max(y for _, y, _ in s) + 24) if s else 0) for s in stacks)
    card_h = 84 + (sum_h + 14 if sum_h else 0) + role_block + stack_h + 44
    h = 70 + card_h + 38
    parts = frame(ctx, h, "Featured work", f"Digital products built at {org['short_name']}")
    for i, prod in enumerate(prods):
        x, y = PAD + i * (cw + gap), 70
        tone = "accent" if i % 2 == 0 else "accent_alt"
        parts.append(rect(x, y, cw, card_h, rx=12, fill=c["surface_alt"], stroke=c["border"]))
        parts.append(rect(x + 16, y + 18, 40, 40, rx=10, fill=c["surface"], stroke=c[tone]))
        parts.append(icon(ctx, prod["glyph"], x + 26, y + 28, 20, tone=tone))
        parts.append(text(x + 70, y + 36, prod["name"], class_="tx b", font_size=19))
        parts.append(text(x + 70, y + 56, prod["domain"], class_="mu", font_size=13))
        parts.append(line(x + 16, y + 74, x + cw - 16, y + 74, stroke=c["border"]))
        cy = y + 96
        for k, row in enumerate(summaries[i]):
            parts.append(text(x + 16, cy + k * 18, row, class_="tx", font_size=12.5))
        cy = y + 84 + (sum_h + 14 if sum_h else 0)
        if roles[i]:
            parts.append(text(x + 16, cy + 2, "ROLE", class_="lb"))
            for k, row in enumerate(roles[i]):
                parts.append(text(x + 16, cy + 20 + k * 16, row, class_="mu", font_size=11.5))
        cy += role_block
        for px, py, item in stacks[i]:
            parts.append(pill(ctx, x + 16 + px, cy + py, item, tone="text", size=10.5))
        fy = y + card_h - 34
        parts.append(line(x + 16, fy, x + cw - 16, fy, stroke=c["border"]))
        parts.append(text(x + 16, fy + 22, org["short_name"].upper(), class_="lb"))
        if prod.get("status"):
            parts.append(pill(ctx, x + cw - 16, fy + 9, prod["status"].upper(), tone=tone, anchor="end", size=9.5))
    parts.append(note(h - 14, "Public descriptions only. Roadmaps, customers and internal architecture are intentionally not shown."))
    desc = "Featured work: " + " ".join(
        f"{p['name']} ({p['domain']}{', ' + p['status'] if p.get('status') else ''}): {p.get('summary', '')}"
        f"{' Role: ' + p['role'] + '.' if p.get('role') else ''}" for p in prods) + f" Built at {org['name']}."
    return document(W, h, "Featured work", desc, parts, css(ctx))


# --- Conceptual architecture -----------------------------------------------------------------

def architecture(m: dict, ctx: Ctx) -> str:
    c = ctx.c
    h = 582
    anim_css = "@keyframes flow{to{stroke-dashoffset:-20}}.flow{stroke-dasharray:3 7;animation:flow 1.4s linear infinite}" + REDUCED
    parts = frame(ctx, h, "Engineering architecture", "Conceptual discipline map · not a depiction of any production system")
    rail_w = 92
    cx0, cx1 = PAD + rail_w + 16, W - PAD - rail_w - 16
    layers = [
        ("Client applications", ["Web · TypeScript, React", "iOS · Swift, SwiftUI", "Android · Kotlin"], "accent"),
        ("API layer", ["REST · OpenAPI contracts", "Authentication & authorization", "Edge · Nginx"], "accent"),
        ("Backend services", ["Reactive services · WebFlux", "Domain logic · Java", "Async workflows"], "accent_alt"),
        ("Data infrastructure", ["PostgreSQL · pgvector", "Redis", "Object storage"], "accent_alt"),
    ]
    ly, lh, lgap = 74, 68, 22
    flows = []
    flow_index = len(parts)
    for i, (title, boxes, tone) in enumerate(layers):
        y = ly + i * (lh + lgap)
        parts.append(rect(cx0, y, cx1 - cx0, lh, rx=10, fill=c["surface_alt"], stroke=c["border"]))
        parts.append(text(cx0 + 14, y + 20, title.upper(), class_="lb"))
        bw = (cx1 - cx0 - 28 - 2 * 10) / 3
        for j, name in enumerate(boxes):
            bx = cx0 + 14 + j * (bw + 10)
            parts.append(rect(bx, y + 30, bw, 28, rx=7, fill=c["surface"], stroke=c[tone], stroke_opacity="0.7"))
            parts.append(text(bx + bw / 2, y + 48, name, class_="tx", font_size=11.5, text_anchor="middle"))
            if i < len(layers) - 1:
                fx = bx + bw / 2
                flows.append(line(fx, y + 58, fx, y + lh + lgap + 30, stroke=c[tone], stroke_width=1.4, class_="flow"))
    parts.insert(flow_index, g(flows, class_="anim"))
    top, bottom = ly, ly + 4 * lh + 3 * lgap
    for x, title, items in ((PAD, "Security", ["AuthN / AuthZ", "Secrets", "SAST", "SBOM", "Dependencies", "Policy gates"]),
                            (W - PAD - rail_w, "Observability", ["Logs", "Metrics", "Traces", "Health", "Alerting", "Dashboards"])):
        parts.append(rect(x, top, rail_w, bottom - top, rx=10, fill=c["surface_alt"], stroke=c["border"]))
        parts.append(icon(ctx, "shield" if title == "Security" else "pulse", x + rail_w / 2 - 10, top + 16, 20,
                          tone="positive" if title == "Security" else "accent"))
        parts.append(text(x + rail_w / 2, top + 58, title, class_="tx b", font_size=12.5, text_anchor="middle"))
        for k, item in enumerate(items):
            parts.append(text(x + rail_w / 2, top + 90 + k * 22, item, class_="mu", font_size=11, text_anchor="middle"))
    # CI/CD pipeline.
    py = bottom + 24
    parts.append(label(PAD, py + 12, "CI/CD · every change"))
    stages = ["Build", "Test", "Scan", "SBOM", "Review", "Release", "Deploy"]
    sw = (W - 2 * PAD - 6 * 8) / len(stages)
    for i, stage in enumerate(stages):
        sx = PAD + i * (sw + 8)
        pts = [(sx, py + 24), (sx + sw - 10, py + 24), (sx + sw, py + 42), (sx + sw - 10, py + 60), (sx, py + 60)]
        if i:
            pts.insert(len(pts), (sx + 10, py + 42))
        parts.append(polygon(pts, fill=c["surface_alt"], stroke=c["positive"] if stage in ("Scan", "SBOM") else c["border"]))
        parts.append(text(sx + sw / 2 + (4 if i else 0), py + 46, stage, class_="tx", font_size=12, text_anchor="middle"))
    # AI-assisted engineering band.
    ay = py + 76
    parts.append(rect(PAD, ay, W - 2 * PAD, 44, rx=10, fill=c["surface_alt"], stroke=c["accent_alt"], stroke_dasharray="5 4"))
    parts.append(icon(ctx, "spark", PAD + 14, ay + 12, 20, tone="accent_alt"))
    parts.append(text(PAD + 44, ay + 27, "AI-assisted engineering", class_="tx b", font_size=13))
    parts.append(text(PAD + 210, ay + 27, "agent orchestration · Claude Code · n8n workflows · automated quality gates",
                      class_="mu", font_size=12))
    desc = ("Conceptual architecture map: client applications, API layer, backend services and data infrastructure, "
            "flanked by security and observability, with a CI/CD pipeline and AI-assisted engineering automation.")
    return document(W, h, "Engineering architecture (conceptual)", desc, parts, css(ctx, anim_css))
