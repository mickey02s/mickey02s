"""Render every asset (3 layouts x light/dark) and the README from metrics.json."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Callable, Dict, List, Tuple

from . import model as model_mod
from . import render_analytics as ra
from . import render_contrib as rc
from . import render_showcase as rs
from .components import LAYOUTS, Ctx
from .safety import UnsafeContent, safe_output_path, validate_svg

Renderer = Callable[[dict, Ctx], str]

ASSETS: Dict[str, Renderer] = {
    "identity/header": ra.header,
    "analytics/overview": ra.overview,
    "contributions/heatmap": rc.heatmap,
    "contributions/snake": rc.snake,
    "contributions/rolling": rc.rolling,
    "contributions/trends": rc.trends,
    "contributions/patterns": rc.patterns,
    "contributions/calendar": rc.year_calendar,
    "contributions/isometric": rc.isometric,
    "analytics/engineering": ra.engineering,
    "achievements/achievements": rs.achievements,
    "technologies/stack": rs.technologies,
    "portfolio/products": rs.products,
    "architecture/architecture": rs.architecture,
}
MODES = ("dark", "light")

# Viewport ranges, measured on github.com/<user> (README column width in brackets):
#   < 768 px    single column   [viewport - 82]        e.g. 320 -> 238, 430 -> 348
#   768-1011 px compact sidebar [398 .. 641]
#   >= 1012 px  full sidebar    [578 .. 846, capped at 1280]
# Layouts are chosen so the effective scale stays near 0.75x-1.4x.
MEDIA = {
    "narrow": ["(max-width: 532px)", "(min-width: 768px) and (max-width: 820px)"],
    "medium": ["(max-width: 1133px)"],
}
# Assets that animate fall back to a static asset when the viewer prefers reduced motion.
REDUCED_FALLBACK = {"contributions/snake": "contributions/heatmap"}


def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def asset_path(name: str, layout: str, mode: str) -> str:
    return f"assets/{name}-{layout}-{mode}.svg"


def render_all(metrics: dict, config_dir: Path) -> Tuple[Dict[str, str], dict]:
    """Return {relative_path: svg} for every asset, layout and theme, plus the view model."""
    profile = load_json(config_dir / "profile.json")
    theme = load_json(config_dir / "theme.json")
    icons = load_json(config_dir / "icons.json")["icons"]
    view = model_mod.build(metrics, profile)
    out: Dict[str, str] = {}
    for name, renderer in ASSETS.items():
        for layout in LAYOUTS:
            for mode in MODES:
                rel = asset_path(name, layout, mode)
                svg = renderer(view, Ctx(mode, theme["themes"][mode], theme["font"], layout, icons))
                validate_svg(svg, rel)
                out[rel] = svg
    return out, view


def _media(queries: List[str], extra: str = "") -> str:
    if not queries:
        return extra
    return ", ".join(f"{q} and {extra}" if extra else q for q in queries)


def picture(name: str, alt: str) -> str:
    """<picture> with sources ordered narrow -> medium -> wide, dark before light, reduced motion first."""
    dark, reduced = "(prefers-color-scheme: dark)", "(prefers-reduced-motion: reduce)"
    sources = []

    def add(target: str, prefix: str = "") -> None:
        for layout in ("narrow", "medium"):
            base = [f"{prefix}{q}" for q in MEDIA[layout]] if prefix else MEDIA[layout]
            sources.append((_media(base, dark), asset_path(target, layout, "dark")))
            sources.append((_media(base), asset_path(target, layout, "light")))
        sources.append((f"{prefix}{dark}" if prefix else dark, asset_path(target, "wide", "dark")))
        if prefix:
            sources.append((reduced, asset_path(target, "wide", "light")))

    if name in REDUCED_FALLBACK:
        add(REDUCED_FALLBACK[name], prefix=f"{reduced} and ")
    add(name)
    alt = alt.replace('"', "&quot;").replace("<", "&lt;")
    lines = ["<picture>"]
    lines += [f'  <source media="{media}" srcset="{src}">' for media, src in sources]
    lines.append(f'  <img alt="{alt}" src="{asset_path(name, "wide", "light")}" width="100%">')
    lines.append("</picture>")
    return "\n".join(lines)


_PICTURE = re.compile(r"\{\{asset:([a-z0-9_/-]+)\|([^}]*)\}\}")
_VAR = re.compile(r"\{\{([a-z0-9_]+)\}\}")


def render_readme(template: str, view: dict) -> str:
    def repl(match: re.Match) -> str:
        name = match.group(1)
        if name not in ASSETS:
            raise UnsafeContent(f"README references unknown asset {name!r}")
        return picture(name, match.group(2).strip())

    pt = view["public_totals"]
    top = sorted(view["achievements"]["items"], key=lambda i: -i.get("tier", 1))[:1] if view["achievements"].get("available") else []
    values = {
        "as_of": view["as_of"].isoformat(),
        "lifetime": f"{view['lifetime']:,}",
        "ytd": f"{view['ytd']['current']:,}",
        "year": str(view["as_of"].year),
        "total365": f"{view['total365']:,}",
        "longest_streak": str(view["streaks"]["longest"]),
        "active_days": str(view["consistency"]["active_days"]),
        "public_prs": f"{pt['pull_requests_opened']:,}",
        "public_merged": f"{pt['pull_requests_merged']:,}",
        "org_name": view["profile"]["organization"]["name"],
        "org_url": view["profile"]["organization"]["url"],
        "login": view["login"],
        "name": view["profile"]["name"],
        "top_achievement": (f"{top[0]['name']} ({(top[0].get('tier_name') or 'default').capitalize()} tier)"
                            if top else "unavailable"),
        "achievements": ", ".join(i["name"] for i in view["achievements"]["items"]) or "unavailable",
    }
    text = _VAR.sub(lambda mt: values[mt.group(1)], template)
    return _PICTURE.sub(repl, text)


def write_outputs(root: Path, metrics: dict, config_dir: Path) -> list:
    assets, view = render_all(metrics, config_dir)
    written = []
    for rel, svg in assets.items():
        target = safe_output_path(root, rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(svg, encoding="utf-8")
        written.append(rel)
    template = (config_dir / "README.template.md").read_text(encoding="utf-8")
    (root / "README.md").write_text(render_readme(template, view), encoding="utf-8")
    return written
