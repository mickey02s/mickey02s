#!/usr/bin/env python3
"""End-to-end refresh: collect -> render into staging -> validate -> atomic publish.

If any step fails the previously published assets, data and README stay untouched.
--offline re-renders from the committed data/metrics.json without calling the API.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from profilekit import ROOT  # noqa: E402
from profilekit.collector import collect  # noqa: E402
from profilekit.generator import write_outputs  # noqa: E402
from profilekit.github_api import ApiError, GitHubClient  # noqa: E402
from profilekit.publish import publish  # noqa: E402
from profilekit.safety import UnsafeContent  # noqa: E402
from profilekit.validation import validate_repository  # noqa: E402


def stage_and_publish(root: Path, metrics: dict) -> None:
    staging = root / ".refresh-staging"
    if staging.exists():
        shutil.rmtree(staging)
    try:
        (staging / "data").mkdir(parents=True)
        shutil.copytree(root / "config", staging / "config")
        (staging / "data" / "metrics.json").write_text(
            json.dumps(metrics, indent=1, sort_keys=True, ensure_ascii=True) + "\n", encoding="utf-8")
        write_outputs(staging, metrics, root / "config")
        errors = validate_repository(staging)
        if errors:
            raise UnsafeContent("validation failed:\n  " + "\n  ".join(errors))
        publish(staging, root)
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def main(argv=None, client_factory=GitHubClient) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--as-of", type=dt.date.fromisoformat, default=None)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    root = args.root
    try:
        if args.offline:
            metrics = json.loads((root / "data" / "metrics.json").read_text(encoding="utf-8"))
        else:
            token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
            if not token:
                raise ApiError("GITHUB_TOKEN is not set")
            profile = json.loads((root / "config" / "profile.json").read_text(encoding="utf-8"))
            privacy = json.loads((root / "config" / "privacy.json").read_text(encoding="utf-8"))
            as_of = args.as_of or dt.datetime.now(dt.timezone.utc).date()
            metrics = collect(client_factory(token), profile["login"], as_of, privacy)
        stage_and_publish(root, metrics)
    except (ApiError, UnsafeContent, OSError, KeyError, ValueError) as exc:
        print(f"refresh failed; previous assets kept. {exc.__class__.__name__}: {exc}", file=sys.stderr)
        return 1
    print("refresh complete: assets, data/metrics.json and README.md published")
    return 0


if __name__ == "__main__":
    sys.exit(main())
