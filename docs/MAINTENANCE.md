# Maintenance

| Task | How |
|---|---|
| Refresh now | Actions → *Refresh profile* → *Run workflow* |
| Change text, technologies, products | Edit `config/profile.json`, then `python3 scripts/refresh.py --offline` and commit |
| Change README layout | Edit `config/README.template.md` (never `README.md` directly) |
| Change colours | Edit `config/theme.json`; the validator rejects colours outside the palette |
| Change technologies | Edit `stack` in `config/profile.json`; brand icons must exist in `config/icons.json` (Simple Icons, CC0), otherwise use a line `glyph` |
| Asset naming | `assets/<group>/<panel>-<narrow\|medium\|wide>-<dark\|light>.svg`; every panel needs all six variants |
| Update actions | Dependabot opens weekly PRs; keep full commit SHAs with the version comment |

## Failure handling

- A failed refresh leaves the last good assets in place and the workflow run fails with a clear message.
- 401: the token is missing or expired. 403 without rate-limit headers: insufficient access. Rate limits are retried
  up to a 90-second budget, server errors with exponential backoff (4 attempts, 20 s timeout each).
- If the achievements page layout changes, the panel switches to "Unavailable"; update `_ACHIEVEMENT` in
  `scripts/profilekit/collector.py`.
- GitHub disables scheduled workflows after 60 days without repository activity; daily refresh commits keep it active.
  If it is disabled, re-enable it in the Actions tab.

## Commits from automation

The refresh job commits as `github-actions[bot]` only when generated content changed, at most once per day.
Those commits do not count toward the owner's contribution graph, so automation cannot inflate the statistics.
