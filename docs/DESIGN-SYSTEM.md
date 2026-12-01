# Design system

## Principles

Quiet surfaces, one accent family, exact numbers, generous spacing. Every panel shares the same frame,
type roles and palette, so the README reads as one dashboard rather than a collage of widgets.

## Responsive layouts

GitHub scales README images to the column width and supports `<picture>` with `media` queries (verified through
GitHub's markdown renderer, which keeps `max-width`, `min-width`, `prefers-color-scheme` and
`prefers-reduced-motion`). Column widths measured on github.com/mickey02s:

| Viewport | 320 | 375 | 390 | 430 | 768 | 1024 | 1280+ |
|---|---|---|---|---|---|---|---|
| README column (px) | 238 | 293 | 308 | 348 | 398 | 590 | 846 |

Every panel is rendered at three canvas widths, chosen per viewport so the effective scale stays at
0.74x-1.4x:

| Layout | Canvas | Selected for | Columns |
|---|---|---|---|
| narrow | 320 | ≤ 532 px, 768–820 px | 1–2 |
| medium | 560 | 533–767 px, 821–1133 px | 2–4 |
| wide | 880 | ≥ 1134 px | 4–5 |

The test suite evaluates these queries against the measured widths and fails if any rendered text would fall
below 10 CSS px.

## Spacing

Panel padding 20 (narrow) / 24. Radius 16 for panels, 12–14 for cards and tiles, 8 for chips. Gaps 12 between
cards, 16–40 between columns. Notes wrap to the panel width.

## Typography (system fonts; SVGs in `<img>` cannot load web fonts)

| Role | Font | Size (canvas units) |
|---|---|---|
| Name | sans 600 | 34 / 40 / 46 |
| Hero value | sans 600 | 26–32 |
| Panel title | sans 600 | 19 |
| Lead / body | sans | 16 / 15 |
| Notes, axis labels | sans | 14 |
| Section label | mono, uppercase, +0.06em | 13.5 (minimum) |

## Colour tokens (`config/theme.json`)

| Token | Dark | Light | Use |
|---|---|---|---|
| surface | `#161B22` | `#F6F8FA` | panel background |
| surface_alt | `#0D1117` | `#FFFFFF` | tiles, inset areas |
| border | `#30363D` | `#D0D7DE` | outlines, grid lines |
| text | `#F0F6FC` | `#24292F` | values, titles |
| muted / subtle | `#8B949E` / `#7D8590` | `#57606A` / `#656D76` | labels / notes |
| accent | `#58A6FF` | `#0969DA` | primary data |
| accent_alt | `#A371F7` | `#8250DF` | secondary series |
| positive / negative | `#3FB950` / `#F85149` | `#1A7F37` / `#CF222E` | growth indicators, security stages |
| tier_gold / silver / bronze | `#E3B341` / `#B1BAC4` / `#D29A6A` | `#9A6700` / `#59636E` / `#8A5A2B` | official achievement tier text |
| heat[0–4] | blue ramp | blue ramp | calendar levels (distinct from GitHub green) |

## Motion

Three subtle animations, none flashing: the header system-graph flow (wide only) and architecture flow lines
(CSS, disabled under `prefers-reduced-motion`), and the contribution snake (inside "More views"). For the snake,
the README's `<picture>` serves the static calendar when the viewer prefers reduced motion; inside the SVG the
cell animations are CSS (disabled by the same query) and the SMIL body is hidden.

## Accessibility

Each SVG has `role="img"`, `<title>` and `<desc>` with the key numbers; README `alt` text is generated from the
same data. All text colours meet WCAG AA (4.5:1) on both surfaces (lowest: light tier_gold 4.57). Measured on `surface`: dark muted 5.62, subtle 4.64;
light muted 6.00, subtle 4.93. Heat-map legends print each level's numeric range, growth uses arrows and signs as well as colour, and
engineering activity is a table of numbers, so no chart depends on colour alone.
