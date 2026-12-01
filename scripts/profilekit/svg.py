"""Minimal, deterministic SVG builder. Every text value is XML-escaped here."""

from __future__ import annotations

from typing import Iterable

_ESCAPES = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}

# Average advance widths (em) for a system UI sans-serif; used for layout only.
_NARROW = set("iljI.,:;'|!()[]{} ")
_WIDE = set("MWmw@%→")


def esc(value: object) -> str:
    text = str(value)
    # Strip characters that are illegal in XML 1.0.
    text = "".join(ch for ch in text if ch in "\t\n\r" or ord(ch) >= 0x20)
    return "".join(_ESCAPES.get(ch, ch) for ch in text)


def num(value: float) -> str:
    """Stable number formatting: at most two decimals, no trailing zeros."""
    out = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return "0" if out in ("-0", "") else out


def text_width(text: str, size: float, weight: int = 400, mono: bool = False) -> float:
    if mono:
        return len(text) * size * 0.6
    total = 0.0
    for ch in text:
        if ch in _NARROW:
            total += 0.28
        elif ch in _WIDE:
            total += 0.85
        elif ch.isdigit():
            total += 0.57
        elif ch.isupper():
            total += 0.64
        else:
            total += 0.5
    return total * size * (1.04 if weight >= 600 else 1.0)


def _attrs(attrs: dict) -> str:
    parts = []
    for key, value in attrs.items():
        if value is None or value is False:
            continue
        name = key.rstrip("_").replace("_", "-")
        if isinstance(value, float):
            value = num(value)
        parts.append(f' {name}="{esc(value)}"')
    return "".join(parts)


def el(tag: str, children: Iterable[str] | str | None = None, **attrs) -> str:
    if children is None:
        return f"<{tag}{_attrs(attrs)}/>"
    body = children if isinstance(children, str) else "".join(children)
    return f"<{tag}{_attrs(attrs)}>{body}</{tag}>"


def text(x: float, y: float, value: object, **attrs) -> str:
    return el("text", esc(value), x=num(x), y=num(y), **attrs)


def rect(x: float, y: float, w: float, h: float, **attrs) -> str:
    return el("rect", None, x=num(x), y=num(y), width=num(max(w, 0)), height=num(max(h, 0)), **attrs)


def line(x1: float, y1: float, x2: float, y2: float, **attrs) -> str:
    return el("line", None, x1=num(x1), y1=num(y1), x2=num(x2), y2=num(y2), **attrs)


def circle(cx: float, cy: float, r: float, **attrs) -> str:
    return el("circle", None, cx=num(cx), cy=num(cy), r=num(r), **attrs)


def path(d: str, **attrs) -> str:
    return el("path", None, d=d, **attrs)


def polygon(points: Iterable[tuple[float, float]], **attrs) -> str:
    return el("polygon", None, points=" ".join(f"{num(x)},{num(y)}" for x, y in points), **attrs)


def g(children: Iterable[str], **attrs) -> str:
    return el("g", list(children), **attrs)


def document(width: int, height: int, title: str, desc: str, body: Iterable[str], style: str = "") -> str:
    head = el("title", esc(title), id="title") + el("desc", esc(desc), id="desc")
    css = el("style", style) if style else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc" fill="none">'
        + head + css + "".join(body) + "</svg>\n"
    )
