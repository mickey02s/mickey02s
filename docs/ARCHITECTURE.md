# Architecture

## Overview

```
GitHub GraphQL + REST (public data)      github.com/<login>?tab=achievements (public HTML)
                 │                                         │
                 ▼                                         ▼
     scripts/profilekit/collector.py  ── privacy filter ── sanitise ──►  data/metrics.json
                                                                            │
                                    scripts/profilekit/model.py (all derived numbers)
                                                                            │
           render_analytics.py · render_contrib.py · render_showcase.py (pure functions)
                                                                            │
                 assets/**/<name>-dark.svg + -light.svg   +   README.md (from config/README.template.md)
                                                                            │
          validation.py (SVG safety, palette, README refs, secrets, denylist) → publish.py (atomic swap)
```

`scripts/refresh.py` runs the whole chain inside `.refresh-staging/` and only swaps the result
into place after validation succeeds. Any failure leaves the previously published files untouched.

## Decisions and trade-offs

| Decision | Alternatives considered | Rationale |
|---|---|---|
| Custom generator, Python standard library only | github-readme-stats, streak-stats, activity-graph, profile-trophy, profile-3d-contrib, Platane/snk, lowlighter/metrics | One design system across every panel; no runtime image endpoints (availability, rate limits, privacy of viewer traffic); no third-party code receiving a token; zero dependency updates. |
| SVGs committed to the repo | Rendering on request via a hosted service | GitHub serves them through its image proxy; the profile keeps working if the workflow or any service is down. |
| Light and dark variants + `<picture>` | Single SVG with CSS `prefers-color-scheme` | GitHub's image proxy renders SVGs in an isolated context; `<picture>` with `media` is the documented, reliable switch. |
| Three layouts per panel (320 / 560 / 880) chosen by width media queries | One wide SVG | A single 880-unit panel shrinks to 0.27x on a 320 px phone (3 px text). Measured column widths drive the breakpoints; see DESIGN-SYSTEM.md. |
| Heatmap as the reduced-motion source for the snake | Animated-only SVG | CSS cannot pause SMIL in every browser; `<picture media="(prefers-reduced-motion: reduce)">` is evaluated by the page itself. |
| Achievement names, tiers and GitHub's own descriptions; no artwork | Re-hosting badge images or drawing look-alike badges | Avoids copying GitHub artwork and counterfeit badges; links to the official page instead. |
| Public-only figures in a separate, labelled strip | Public PR counts as headline tiles | Public PR totals do not describe private work and must not read as lifetime engineering totals. |
| Custom snake (SMIL) | Platane/snk action | Same palette and grid as the heatmap, no extra pinned action, deterministic output. |
| Animation via CSS for header/architecture (honours `prefers-reduced-motion`) and SMIL for the snake | JavaScript | Scripts are never executed in README images and are rejected by the validator. |
| `GITHUB_TOKEN` only | Personal access token | Public data needs no extra scope. See [PRIVACY.md](PRIVACY.md) for what a PAT would change. |
| Square-root scales for yearly bars and isometric heights | Linear | Keeps small years visible next to a large year without hiding the real values (labels show exact numbers). |
| Percentage change suppressed when the baseline is under 30; ratio shown above +400 % | Always show % | Avoids meaningless figures such as "+26,000 %". |

## Determinism

Rendering is a pure function of `data/metrics.json` and `config/` (including `config/icons.json`). Numbers are formatted with fixed
precision, element order is fixed, and no clock is read during rendering (the date shown is
`metrics.as_of`). The `Validate` workflow re-renders from the committed data and fails on any byte difference.

## Module map

| Path | Responsibility |
|---|---|
| `scripts/profilekit/github_api.py` | HTTP client: timeouts, retries, rate limits, pagination |
| `scripts/profilekit/collector.py` | Queries and privacy filtering → normalised metrics |
| `scripts/profilekit/analytics.py` | Pure calendar maths (windows, streaks, YoY, leap years) |
| `scripts/profilekit/model.py` | Single source of every displayed number |
| `scripts/profilekit/components.py`, `svg.py` | Design-system primitives and escaping |
| `scripts/profilekit/render_*.py` | One function per panel |
| `scripts/profilekit/safety.py`, `validation.py` | SVG allow-list, input sanitisation, path checks, secret scan |
| `scripts/profilekit/publish.py` | All-or-nothing swap of `assets/`, `data/`, `README.md` |
