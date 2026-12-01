#!/usr/bin/env python3
"""Collect public GitHub metrics into data/metrics.json (or --out).

Token: GITHUB_TOKEN (or GH_TOKEN) from the environment. Never printed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from profilekit import ROOT  # noqa: E402
from profilekit.collector import collect  # noqa: E402
from profilekit.github_api import GitHubClient  # noqa: E402


def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def today_utc() -> dt.date:
    return dt.datetime.now(dt.timezone.utc).date()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "metrics.json")
    parser.add_argument("--as-of", type=dt.date.fromisoformat, default=None, help="UTC date (default: today)")
    args = parser.parse_args(argv)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print("GITHUB_TOKEN is not set", file=sys.stderr)
        return 2
    profile = load_json(ROOT / "config" / "profile.json")
    privacy = load_json(ROOT / "config" / "privacy.json")
    metrics = collect(GitHubClient(token), profile["login"], args.as_of or today_utc(), privacy)
    write_json(args.out, metrics)
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
