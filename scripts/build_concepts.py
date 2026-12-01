#!/usr/bin/env python3
"""Render the three visual concepts into concepts/<id>/ (design/concepts branch only).

usage: build_concepts.py GRAPHICS_DIR ICON_DIR
GRAPHICS_DIR holds the snake/3D outputs of the concept-graphics workflow; ICON_DIR the vetted skill-icons SVGs.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from profilekit import ROOT  # noqa: E402
from profilekit import concepts as cc  # noqa: E402
from profilekit import model as model_mod  # noqa: E402
from profilekit.safety import validate_svg  # noqa: E402

THREE_D = {"a": ("3d/profile-night-view.svg", "3d/profile-gitblock.svg"),
           "b": ("3d/profile-night-rainbow.svg", "3d/profile-season.svg")}

ORDER = {
    "a": ["banner", "typing", "achievements", "trophies", "stats|streak", "heatmap", "monthly", "snake", "landscape",
          "tech", "languages", "innovio"],
    "b": ["banner", "typing", "achievements|trophies", "stats|streak", "heatmap", "monthly", "snake", "landscape",
          "tech", "languages", "innovio"],
    "c": ["banner", "typing", "achievements", "numbers", "heatmap", "monthly", "snake", "landscape", "tech",
          "languages", "innovio"],
}

ALT = {
    "banner": "{name}: Software Engineering, Architecture, Innovation.",
    "typing": "System Architecture · Backend Engineering · DevSecOps Engineering · AI Agent Orchestration",
    "achievements": "Official GitHub achievements: {achievements}.",
    "trophies": "Custom trophies computed from contribution data (not GitHub badges).",
    "stats": "GitHub stats: {lifetime} total contributions.",
    "streak": "Current streak {current} days, longest streak {longest} days.",
    "heatmap": "{total365} contributions in the last year.",
    "monthly": "Contributions per month over the last 12 months.",
    "snake": "Snake eating the contribution graph.",
    "landscape": "3D contribution landscape.",
    "tech": "Tech stack icons.",
    "languages": "Languages used across engineering work.",
    "innovio": "Innovio products: Marketly, Kinoria, GoLux.",
    "numbers": "{lifetime} contributions; current streak {current} days; longest streak {longest} days.",
}


def picture(prefix: str, name: str, alt: str, width: str = "100%") -> str:
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{prefix}/{name}-dark.svg">'
            f'<img alt="{alt}" src="{prefix}/{name}-light.svg" width="{width}"></picture>')


def main(gfx: Path, icons: Path) -> None:
    metrics = json.loads((ROOT / "data" / "metrics.json").read_text())
    profile = json.loads((ROOT / "config" / "profile.json").read_text())
    m = model_mod.build(metrics, profile)
    values = {"name": profile["name"], "lifetime": f"{m['lifetime']:,}", "total365": f"{m['total365']:,}",
              "current": m["streaks"]["current"], "longest": m["streaks"]["longest"],
              "achievements": ", ".join(i["name"] for i in m["achievements"]["items"])}
    for cid in cc.CONCEPTS:
        out = ROOT / "concepts" / cid
        shutil.rmtree(out, ignore_errors=True)
        (out / "assets").mkdir(parents=True)
        for mode in ("dark", "light"):
            files = {
                "banner": cc.banner(m, cid, mode), "typing": cc.typing(m, cid, mode),
                "achievements": cc.achievements(m, cid, mode), "trophies": cc.trophies(m, cid, mode),
                "stats": cc.stats(m, cid, mode), "streak": cc.streak(m, cid, mode),
                "heatmap": cc.heatmap(m, cid, mode), "monthly": cc.monthly(m, cid, mode),
                "tech": cc.tech(m, cid, mode, icons), "languages": cc.languages(m, cid, mode),
                "innovio": cc.innovio(m, cid, mode),
            }
            files["snake"] = (gfx / f"snake-{cid}-{mode}.svg").read_text()
            if cid in THREE_D:
                files["landscape"] = cc.clean_3d((gfx / THREE_D[cid][0 if mode == "dark" else 1]).read_text())
            else:
                files["landscape"] = cc.landscape(m, cid, mode)
            if cid == "b":
                files["achievements"] = cc.achievements_half(m, cid, mode)
                files["trophies"] = cc.trophies_half(m, cid, mode)
                files["tech"] = cc.tech_dense(m, cid, mode, icons)
            if cid == "c":
                files["achievements"] = cc.achievements_line(m, cid, mode)
                files["numbers"] = cc.numbers(m, cid, mode)
                for unused in ("trophies", "stats", "streak"):
                    files.pop(unused)
            for name, svg in files.items():
                if name != "snake":  # third-party snake output keeps its own structure
                    validate_svg(svg, f"concepts/{cid}/{name}-{mode}.svg")
                (out / "assets" / f"{name}-{mode}.svg").write_text(svg, encoding="utf-8")
        md = [f"<!-- Concept {cid.upper()}: {cc.CONCEPTS[cid]['name']} (preview, not published) -->", ""]
        for item in ORDER[cid]:
            if "|" in item:
                a, b = item.split("|")
                md.append('<p align="center">' + picture("assets", a, ALT[a].format(**values), "49%") + " "
                          + picture("assets", b, ALT[b].format(**values), "49%") + "</p>")
            else:
                md.append(picture("assets", item, ALT[item].format(**values)))
            md.append("")
        md.append('<p align="center"><sub>Official badges: <a href="https://github.com/mickey02s?tab=achievements">'
                  "github.com/mickey02s?tab=achievements</a> · Contributions include anonymous private activity · "
                  '<a href="docs/README.md">methodology</a></sub></p>')
        (out / "README.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        print(f"concept {cid}: {len(list((out / 'assets').glob('*.svg')))} assets")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
