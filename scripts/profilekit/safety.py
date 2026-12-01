"""Input sanitisation, SVG safety validation, path checks and secret scanning."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

SVG_NS = "{http://www.w3.org/2000/svg}"

ALLOWED_ELEMENTS = {
    "svg", "g", "defs", "title", "desc", "style", "rect", "circle", "ellipse", "line",
    "polyline", "polygon", "path", "text", "tspan", "linearGradient", "radialGradient",
    "stop", "clipPath", "mask", "pattern", "animate", "animateMotion", "animateTransform",
    "set", "mpath",
}
MAX_SVG_BYTES = 600_000

_LOGIN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
_REPO = re.compile(r"^[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100}$")
_LABEL = re.compile(r"^[A-Za-z0-9 .+#'()&/-]{1,48}$")
_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
_ASSET_PATH = re.compile(r"^assets/[a-z0-9_-]+/[a-z0-9_-]+-(narrow|medium|wide)-(dark|light)\.svg$")

SECRET_PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{40,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"xox[abposr]-[A-Za-z0-9-]{10,}"),
]


class UnsafeContent(ValueError):
    pass


def valid_login(value: str) -> str:
    if not isinstance(value, str) or not _LOGIN.match(value):
        raise UnsafeContent(f"invalid GitHub login: {value!r}")
    return value


def safe_repo_name(value: object) -> str | None:
    return value if isinstance(value, str) and _REPO.match(value) else None


def safe_label(value: object) -> str | None:
    """API-derived short labels (languages, achievements). Rejects anything unusual."""
    return value if isinstance(value, str) and _LABEL.match(value) else None


def safe_color(value: object, fallback: str) -> str:
    return value.upper() if isinstance(value, str) and _HEX.match(value) else fallback


def safe_int(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise UnsafeContent(f"expected non-negative integer, got {value!r}")
    return value


def safe_output_path(root: Path, relative: str) -> Path:
    """Resolve an asset path and refuse anything outside root/assets."""
    if not _ASSET_PATH.match(relative):
        raise UnsafeContent(f"unexpected asset path: {relative!r}")
    target = (root / relative).resolve()
    base = (root / "assets").resolve()
    if base not in target.parents:
        raise UnsafeContent(f"asset path escapes root: {relative!r}")
    return target


def _local_ref(value: str) -> bool:
    return value.startswith("#")


def _check_css(css: str, where: str) -> None:
    lowered = css.lower()
    for bad in ("@import", "javascript:", "expression(", "behavior:", "-moz-binding"):
        if bad in lowered:
            raise UnsafeContent(f"{where}: forbidden CSS construct {bad!r}")
    for ref in re.findall(r"url\(\s*['\"]?([^)'\"]*)", lowered):
        if not ref.startswith("#"):
            raise UnsafeContent(f"{where}: external url() reference {ref!r}")


def validate_svg(content: str, name: str = "svg") -> ET.Element:
    """Raise UnsafeContent unless the SVG is self-contained and script-free."""
    if len(content.encode("utf-8")) > MAX_SVG_BYTES:
        raise UnsafeContent(f"{name}: exceeds {MAX_SVG_BYTES} bytes")
    upper = content.upper()
    if "<!DOCTYPE" in upper or "<!ENTITY" in upper or "<?XML-STYLESHEET" in upper:
        raise UnsafeContent(f"{name}: DOCTYPE, entity or stylesheet declarations are not allowed")
    if "<![CDATA[" in upper:
        raise UnsafeContent(f"{name}: CDATA sections are not allowed")
    try:
        root = ET.fromstring(content)
    except ET.ParseError as exc:
        raise UnsafeContent(f"{name}: not well-formed XML ({exc})") from exc
    if root.tag != SVG_NS + "svg":
        raise UnsafeContent(f"{name}: root element must be namespaced <svg>")
    if not root.get("viewBox"):
        raise UnsafeContent(f"{name}: missing viewBox")
    if root.get("role") != "img" or root.find(SVG_NS + "title") is None:
        raise UnsafeContent(f"{name}: missing accessible role/title")
    for node in root.iter():
        if not isinstance(node.tag, str) or not node.tag.startswith(SVG_NS):
            raise UnsafeContent(f"{name}: foreign element {node.tag!r}")
        tag = node.tag[len(SVG_NS):]
        if tag not in ALLOWED_ELEMENTS:
            raise UnsafeContent(f"{name}: element <{tag}> is not allowed")
        for attr, value in node.attrib.items():
            local = attr.split("}")[-1].lower()
            low = value.strip().lower()
            if local.startswith("on"):
                raise UnsafeContent(f"{name}: event handler attribute {attr!r}")
            if local == "href" and not _local_ref(value.strip()):
                raise UnsafeContent(f"{name}: external href {value!r}")
            if "javascript:" in low or "data:" in low:
                raise UnsafeContent(f"{name}: script or data URI in {attr!r}")
            if local == "style" or "url(" in low:
                _check_css(value, f"{name} @{attr}")
        if tag == "style":
            _check_css(node.text or "", f"{name} <style>")
    return root


def scan_secrets(text: str) -> list[str]:
    return [p.pattern for p in SECRET_PATTERNS if p.search(text)]


def scan_denylist(text: str, terms: list[str]) -> list[str]:
    lowered = text.lower()
    return [t for t in terms if t and t.lower() in lowered]
