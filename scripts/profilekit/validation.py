"""Repository-level validation: SVG safety, theme consistency, README references, privacy, secrets."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List

from .safety import UnsafeContent, scan_denylist, scan_secrets, validate_svg

_HEX = re.compile(r"#[0-9A-Fa-f]{6}\b")
_VARIANT = re.compile(r"-(narrow|medium|wide)-(dark|light)\.svg$")
_FONT_SIZE = re.compile(r'font-size="([0-9.]+)"')
MIN_FONT = 13.5
_README_ASSET = re.compile(r'(?:src|srcset)="([^"]+)"')
TEXT_SUFFIXES = {".md", ".json", ".py", ".yml", ".yaml", ".svg", ".txt", ".toml", ".cfg"}
SKIP_DIRS = {".git", "__pycache__", ".refresh-staging", ".refresh-backup"}


def theme_palette(theme: dict, mode: str) -> set:
    colors = set()
    for value in theme["themes"][mode].values():
        for item in value if isinstance(value, list) else [value]:
            colors.add(item.upper())
    return colors


def check_assets(root: Path, theme: dict, extra_colors: set) -> List[str]:
    errors: List[str] = []
    svgs = sorted((root / "assets").rglob("*.svg"))
    if not svgs:
        return ["no SVG assets found"]
    for svg in svgs:
        rel = svg.relative_to(root).as_posix()
        content = svg.read_text(encoding="utf-8")
        try:
            validate_svg(content, rel)
        except UnsafeContent as exc:
            errors.append(str(exc))
            continue
        match = _VARIANT.search(svg.name)
        if match is None:
            errors.append(f"{rel}: asset name must end in -<narrow|medium|wide>-<dark|light>.svg")
            continue
        mode = match.group(2)
        stem = svg.name[:match.start()]
        for layout in ("narrow", "medium", "wide"):
            for theme_mode in ("dark", "light"):
                if not svg.with_name(f"{stem}-{layout}-{theme_mode}.svg").exists():
                    errors.append(f"{rel}: missing variant {stem}-{layout}-{theme_mode}.svg")
        small = [float(s) for s in _FONT_SIZE.findall(content) if float(s) < MIN_FONT]
        if small:
            errors.append(f"{rel}: text smaller than {MIN_FONT} canvas units: {sorted(set(small))}")
        stray = {c.upper() for c in _HEX.findall(content)} - theme_palette(theme, mode) - extra_colors
        if stray:
            errors.append(f"{rel}: colours outside the {mode} palette: {sorted(stray)}")
    return errors


def check_readme(root: Path) -> List[str]:
    readme = (root / "README.md").read_text(encoding="utf-8")
    errors = []
    refs = _README_ASSET.findall(readme)
    if not refs:
        errors.append("README.md references no assets")
    for ref in refs:
        if re.match(r"^[a-z]+:", ref) or ref.startswith("/") or ".." in ref:
            errors.append(f"README.md: non-local image reference {ref!r}")
        elif not (root / ref).is_file():
            errors.append(f"README.md: missing asset {ref}")
    if "{{" in readme:
        errors.append("README.md: unrendered template placeholder")
    return errors


def iter_text_files(root: Path):
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix in TEXT_SUFFIXES and not (SKIP_DIRS & set(path.relative_to(root).parts)):
            yield path


def check_secrets_and_privacy(root: Path, denylist: List[str]) -> List[str]:
    errors = []
    for path in iter_text_files(root):
        rel = path.relative_to(root).as_posix()
        content = path.read_text(encoding="utf-8", errors="replace")
        for pattern in scan_secrets(content):
            errors.append(f"{rel}: possible secret matching {pattern}")
        if denylist and rel != ".privacy-denylist":
            for term in scan_denylist(content, denylist):
                errors.append(f"{rel}: contains denylisted term (#{denylist.index(term)})")
    return errors


def load_denylist(root: Path) -> List[str]:
    """Optional, git-ignored list of confidential terms (one per line) for local pre-publish scans."""
    path = root / ".privacy-denylist"
    if not path.exists():
        return []
    return [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]


def validate_repository(root: Path) -> List[str]:
    theme = json.loads((root / "config" / "theme.json").read_text(encoding="utf-8"))
    metrics_path = root / "data" / "metrics.json"
    extra = set()
    if metrics_path.exists():
        metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        extra = {i["color"].upper() for i in metrics.get("languages", {}).get("items", [])}
    errors = check_assets(root, theme, extra)
    errors += check_readme(root)
    errors += check_secrets_and_privacy(root, load_denylist(root))
    return errors
