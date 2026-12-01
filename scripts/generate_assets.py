#!/usr/bin/env python3
"""Render all SVG assets (light + dark) and README.md from data/metrics.json."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from profilekit import ROOT  # noqa: E402
from profilekit.generator import write_outputs  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", type=Path, default=ROOT / "data" / "metrics.json")
    parser.add_argument("--out", type=Path, default=ROOT, help="output root (assets/ and README.md)")
    args = parser.parse_args(argv)
    metrics = json.loads(args.metrics.read_text(encoding="utf-8"))
    written = write_outputs(args.out, metrics, ROOT / "config")
    print(f"rendered {len(written)} SVG assets and README.md into {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
