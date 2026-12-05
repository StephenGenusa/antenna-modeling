# Diagram design system

Shared tokens for all 15 diagrams. Every diagram is authored as hand-written SVG with a
`viewBox` so it scales into slides, cheatsheets, and the master document without re-authoring.

## Rendering constraint

Diagrams are rendered by `rsvg-convert` (librsvg 2.52). That means:

- **Fonts must exist on this machine.** Use `font-family="DejaVu Sans, Liberation Sans, sans-serif"`.
  Verified present: DejaVu Sans, DejaVu Sans Mono, Liberation Sans.
- No CSS custom properties, no `@media` queries, no external references. librsvg support is
  partial and unreliable — set every attribute inline.
- No web fonts, no external images. Diagrams must render offline.

## Background rule

Every diagram paints its **own** background rectangle in `--paper`. Diagrams are not transparent.
This is deliberate: a transparent diagram inherits whatever is behind it, and these are dropped
into PowerPoint slides, a printed cheatsheet, and a web page. Painting the ground makes each
diagram self-contained and legible everywhere, at the cost of not adapting to a dark theme.

## Palette

| Token | Hex | Use |
|---|---|---|
| `paper` | `#fbfaf7` | diagram background |
| `ink` | `#1c1c1a` | primary text, key strokes |
| `ink-mid` | `#55534e` | secondary text, labels |
| `ink-soft` | `#8a8781` | captions, footnotes |
| `rule` | `#d5d2cb` | gridlines, table rules, leader lines |
| `accent` | `#b0442a` | the one thing the reader must see |
| `accent-soft` | `#e8d5cd` | accent fills |
| `cool` | `#2f5d78` | secondary data series |
| `cool-soft` | `#d3e0e8` | cool fills |
| `warn` | `#9a6b1e` | warnings, "don't do this" |
| `good` | `#4a6b3c` | "do this" |

## Type scale

| Role | Size | Weight |
|---|---|---|
| Diagram title | 30 | 700 |
| Subtitle | 17 | 400, `ink-mid` |
| Section label | 19 | 700 |
| Body / table cell | 16 | 400 |
| Axis + small label | 14 | 400 |
| Caption / footnote | 13 | 400, `ink-soft` |

Minimum rendered size is 13 units. Anything smaller does not survive a projector or a printed
5×8 card.

## Stroke weights

| Role | Width |
|---|---|
| Primary object outline | 2.5 |
| Secondary outline | 1.75 |
| Leader line / gridline | 1 |
| Emphasis (the point of the diagram) | 3.5 |

## Rules

1. **No information carried by color alone.** Every color distinction is also a label, a shape,
   a fill pattern, or a stroke-weight difference. Assume a grayscale photocopy and a
   red-green colorblind reader.
2. **One accent per diagram.** `accent` marks the single thing the reader must take away.
   If everything is accented, nothing is.
3. **Label directly, don't build legends.** A leader line to the object beats a key in the corner.
4. **Numbers come from the master document.** No diagram may invent or round a figure
   differently than `portable-vertical-reference.md`.
5. **Scale drawings are actually to scale.** If a diagram claims relative area or thread pitch,
   the geometry is computed, not eyeballed.
