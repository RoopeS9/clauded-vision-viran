# Design system: "the drawing set"

One visual language for every deliverable: proof page, pipeline demo, field guide, live page, teaser.

## Subject and job
Buildings announce what they'll buy, years early. The audience is Viran's judges (procurement-data people) and, later,
suppliers. The job of every page: show what we saw, what we predicted, what happened, and why you can trust it.
The subject's own vernacular is the **architect's drawing set**: line drawings on white paper, dimension lines, grid
bubbles, section cuts, hatching, revision clouds, a title block in the corner of every sheet. We borrow that, sparingly,
where it carries information.

## Tokens
| Name | Light (paper) | Dark (blueprint) | Use |
|---|---|---|---|
| `--paper` | `#FFFFFF` | `#0E2442` | background (dark mode is a cyanotype, not near-black) |
| `--ink` | `#17202C` | `#E9EFF8` | text, primary lines |
| `--line` | `#C8D0DB` | `#3D5A82` | grid, secondary lines, frames |
| `--wash` | `#F2F5F9` | `#14305A` | quiet fills (sheet margins, table stripes) |
| `--draft` | `#1F4FA3` | `#8CB6FF` | the one accent: predictions, windows, links |
| `--go` | `#1F8A4C` | `#5FD39A` | only "act now" (green light) and hits |
| `--wait` | `#A86A0A` | `#F0B54D` | yellow light only |
| `--stop` | `#B4372B` | `#FF8A7A` | red light / misses only |

Status colours appear only on traffic lights, hit/miss marks and their legends. Everything else is ink, line and draft blue.

## Type
- **Archivo** (Google Fonts, variable `wdth 62..125`, `wght 100..900`) is the only family:
  `https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&display=swap`
- Body: Archivo 100 width, 400, 17px/1.55, max 68ch.
- Headings: Archivo 112 width, 700, sentence case. Scale 17 / 21 / 28 / 40 / 64 (1.333 ratio, set H1 at 40–64).
- Figures and drawing labels (dates, day counts, sheet numbers, dimension text): Archivo **75 width (condensed)**, 600,
  `font-variant-numeric: tabular-nums`. This replaces monospace entirely.
- Big numbers (593 days, 3/4) are set in condensed 800 at 64–96px as part of a drawing (on a dimension line), not as a
  stat tile.
- No all-caps labels, no eyebrow above every heading, no middle-dot meta strings, no arrow glyphs appended to links.

## The one bold element: dimension-line timelines
Every dated claim is drawn as a **dimension line** on a time axis: tick marks at the two dates, the span labelled in the
middle ("593 days"), extension lines down to the axis. The predicted window is a **hatched band** (45° draft-blue
hatching) on the same axis; the actual call is a solid ink marker with a leader line to its notice id. A hit is a call
inside the hatch. This device appears on the proof page, the pipeline demo, the live page result card and the teaser,
always meaning the same thing. Keep everything around it quiet.

## Structure devices (only where they carry information)
- **Title block** (bottom of each page or sheet, bordered, small): project, sheet title, revision = the git commit that
  froze the rule or produced the numbers, date, source files. Provenance is the content.
- **Grid bubbles** (circled letters) label the stages of a sequence that really is a sequence: the pipeline steps
  (find, read, check, predict, decide) and the signal-testing loop. Nowhere else.
- **Section-cut hatching** marks what was held out / not yet scored.
- Frames are 1px `--line` rectangles with square corners and generous inner space (32px+); not cards, no shadows, no
  gradients. Hierarchy comes from size, weight and spacing.
- Left-aligned layout, one reading column (≤ 720px) with wide figures allowed to break out to 1040px.

## Motion
One orchestrated moment per page at most (for example the dimension line drawing itself when the proof section enters).
Respect `prefers-reduced-motion`. Motion that answers a click (expanding a case, switching a replay) is welcome.

## Words
Plain, active, sentence case. Say what we saw, what we predicted, what happened. Name misses as misses.

## Teaser
Same palette and font. White paper, ink lines, light grey model faces with soft shadows (an architect's white study
model), draft-blue for predictions and signals, green only when the light turns green. Annotations on screen use the
dimension-line and leader-line vocabulary above.
