"""Render every asset (light + dark) and the README from metrics.json."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Callable, Dict, Tuple

from . import model as model_mod
from . import render_analytics as ra
from . import render_contrib as rc
from . import render_showcase as rs
from .components import Ctx
from .safety import UnsafeContent, safe_output_path, validate_svg

Renderer = Callable[[dict, Ctx], str]

ASSETS: Dict[str, Renderer] = {
    "identity/header": ra.header,
    "analytics/overview": ra.overview,
    "contributions/heatmap": rc.heatmap,
    "contributions/calendar": rc.year_calendar,
    "contributions/isometric": rc.isometric,
    "contributions/snake": rc.snake,
    "contributions/rolling": rc.rolling,
    "contributions/patterns": rc.patterns,
    "contributions/trends": rc.trends,
    "analytics/engineering": ra.engineering,
    "achievements/achievements": rs.achievements,
    "technologies/stack": rs.technologies,
    "portfolio/products": rs.products,
    "architecture/architecture": rs.architecture,
}
MODES = ("dark", "light")


def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def render_all(metrics: dict, config_dir: Path) -> Tuple[Dict[str, str], dict]:
    """Return {relative_path: svg} for every asset and theme, plus the view model."""
    profile = load_json(config_dir / "profile.json")
    theme = load_json(config_dir / "theme.json")
    view = model_mod.build(metrics, profile)
    out: Dict[str, str] = {}
    for name, renderer in ASSETS.items():
        for mode in MODES:
            rel = f"assets/{name}-{mode}.svg"
            svg = renderer(view, Ctx(mode, theme["themes"][mode], theme["font"]))
            validate_svg(svg, rel)
            out[rel] = svg
    return out, view


_PICTURE = re.compile(r"\{\{asset:([a-z0-9_/-]+)\|([^}]*)\}\}")
_VAR = re.compile(r"\{\{([a-z0-9_]+)\}\}")
_IF = re.compile(r"\{\{if:([a-z0-9_]+)\}\}\n?(.*?)\{\{endif:\1\}\}\n?", re.S)
_LINK_LABEL = re.compile(r"^[A-Za-z0-9 .,&'()/-]{1,40}$")
_LINK_URL = re.compile(r"^https://[A-Za-z0-9.-]+(?:/[A-Za-z0-9._~/%-]*)?$")


def _flags(view: dict) -> dict:
    """Template conditions: panels that would only show empty data are left out of the README."""
    return {
        "has_public_code": bool(view["languages"]["items"]),
    }


def _links(profile: dict) -> str:
    out = []
    for link in profile.get("links", []):
        label_, url = link.get("label", ""), link.get("url", "")
        if not _LINK_LABEL.match(label_) or not _LINK_URL.match(url):
            raise UnsafeContent(f"invalid profile link {link!r}")
        out.append(f"[{label_}]({url})")
    return " · ".join(out)


def render_readme(template: str, view: dict) -> str:
    def picture(match: re.Match) -> str:
        name, alt = match.group(1), match.group(2).strip()
        if name not in ASSETS:
            raise UnsafeContent(f"README references unknown asset {name!r}")
        alt = alt.replace('"', "&quot;").replace("<", "&lt;")
        return (
            "<picture>\n"
            f'  <source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">\n'
            f'  <source media="(prefers-color-scheme: light)" srcset="assets/{name}-light.svg">\n'
            f'  <img alt="{alt}" src="assets/{name}-light.svg" width="100%">\n'
            "</picture>"
        )

    flags = _flags(view)

    def condition(match: re.Match) -> str:
        if match.group(1) not in flags:
            raise UnsafeContent(f"README uses unknown condition {match.group(1)!r}")
        return match.group(2) if flags[match.group(1)] else ""

    template = _IF.sub(condition, template)
    pt = view["public_totals"]
    products = view["profile"]["products"]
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
        "links": _links(view["profile"]),
        "product_names": ", ".join(p["name"] for p in products),
        "products_alt": " ".join(f"{p['name']} ({p['domain']}): {p.get('summary', '')}" for p in products),
    }
    text = _VAR.sub(lambda mt: values[mt.group(1)], template)
    return _PICTURE.sub(picture, text)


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
