# Design system

## Principles

Quiet surfaces, one accent family, exact numbers, generous spacing. Every panel shares the same frame,
type roles and palette, so the README reads as one dashboard rather than a collage of widgets.

## Grid and spacing

- Canvas width 880 px for every panel (scales to the README column); 24 px outer padding.
- Panel: radius 14, 1 px border, title row at y = 38, divider at y = 54, content from y = 64.
- Tiles: radius 10, 12 px gutters, 14 px inner padding. Spacing steps: 4 / 8 / 12 / 16 / 24.

## Typography (system fonts; SVGs in `<img>` cannot load web fonts)

| Role | Font | Size | Weight |
|---|---|---|---|
| Display (name) | sans | 46 | 600 |
| Panel title | sans | 17 | 600 |
| Metric value | sans | 24–28 | 600 |
| Body / tile label | sans | 12.5–14 | 400 |
| Section label | mono, uppercase, +0.08em | 11 | 400 |
| Meta / scope tags | mono | 9.5–11.5 | 400 |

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
| heat[0–4] | blue ramp | blue ramp | calendar levels (distinct from GitHub green) |

## Motion

Only three animations: header cursor and system-graph flow, architecture flow lines (CSS, disabled under
`prefers-reduced-motion`), and the contribution snake (SMIL, ~30 s loop with a rest phase). No looping
animation on data values.

## Accessibility

Each SVG has `role="img"`, `<title>` and `<desc>` with the key numbers; README `alt` text is generated from the
same data. All text colours meet WCAG AA (4.5:1) on both surfaces. Measured on `surface`: dark muted 5.62, subtle 4.64;
light muted 6.00, subtle 4.93. Heat-map level colours are decorative encodings backed by exact numbers in text.
