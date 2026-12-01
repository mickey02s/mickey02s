# Installation

Requirements: Python 3.9+ (standard library only) and, for live data, a GitHub token.

```bash
git clone git@github.com:mickey02s/mickey02s.git && cd mickey02s
python3 -m unittest discover -s tests -t .        # run the test suite
python3 scripts/refresh.py --offline              # re-render from committed data/metrics.json
GITHUB_TOKEN=$(gh auth token) python3 scripts/refresh.py   # collect live data, render, validate, publish
python3 scripts/validate_assets.py                # validate the working tree
```

Individual steps:

```bash
python3 scripts/collect_metrics.py --out /tmp/metrics.json [--as-of YYYY-MM-DD]
python3 scripts/generate_assets.py --metrics /tmp/metrics.json --out /tmp/preview
```

Running `refresh.py` locally with an owner token is safe: private nodes are filtered in code, not just by
token scope. Optionally create a `.privacy-denylist` (git-ignored, one term per line) to scan the output for
internal names before committing.

## GitHub setup

- Repository: public, named exactly like the account (`mickey02s/mickey02s`) so GitHub shows the README on the profile.
- Actions: default `GITHUB_TOKEN`; the refresh job requests `contents: write`, everything else is read-only.
- Profile setting "Include private contributions on my profile" controls whether anonymous private counts are public.
