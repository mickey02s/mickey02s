#!/usr/bin/env python3
"""Validate assets, README references, theme palette, secrets and (optionally) a local privacy denylist."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from profilekit import ROOT  # noqa: E402
from profilekit.validation import validate_repository  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    errors = validate_repository(args.root)
    for err in errors:
        print(f"ERROR {err}", file=sys.stderr)
    count = len(list((args.root / "assets").rglob("*.svg")))
    print(f"validated {count} SVG assets: {'FAILED' if errors else 'OK'} ({len(errors)} errors)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
