---
name: Bhayli Air (KHJ230)
description: A 15-day AQI forecast set on a visible construction grid, in the manner of a gridded type specimen.
colors:
  paper: "#ffffff"
  grey-1: "#f6f8fb"
  grey-2: "#e4eaf2"
  grey-3: "#c4cdd9"
  grey-4: "#8a94a2"
  grey-5: "#5a626d"
  grey-6: "#2c3139"
  ink: "#111418"
  construction-blue: "#0057ff"
  construction-blue-ink: "#0043c7"
  construction-blue-wash: "#e8f0ff"
  grid-major: "#dbe5ff"
  grid-minor: "#eef3ff"
  cpcb-good: "#009865"
  cpcb-satisfactory: "#a3c853"
  cpcb-moderate: "#fff833"
  cpcb-poor: "#f29c33"
  cpcb-very-poor: "#e93f33"
  cpcb-severe: "#af2d24"
typography:
  display:
    fontFamily: "Chakra Petch, Archivo, sans-serif"
    fontSize: "clamp(40px, 5vw, 76px)"
    fontWeight: 700
    lineHeight: 0.95
    letterSpacing: "-0.01em"
  headline:
    fontFamily: "Chakra Petch, Archivo, sans-serif"
    fontSize: "clamp(30px, 2.8vw, 42px)"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "0em"
  readout:
    fontFamily: "Chakra Petch, Archivo, sans-serif"
    fontSize: "clamp(28px, 2.6vw, 40px)"
    fontWeight: 700
    lineHeight: 1
  title:
    fontFamily: "Chakra Petch, Archivo, sans-serif"
    fontSize: "18px"
    fontWeight: 600
    letterSpacing: "0.06em"
  body:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.5
    fontFeature: "tnum"
  small:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    fontFeature: "tnum"
  label:
    fontFamily: "Chakra Petch, Archivo, sans-serif"
    fontSize: "13px"
    fontWeight: 600
    letterSpacing: "0.08em"
rounded:
  none: "0px"
spacing:
  cell: "24px"
  cell-mobile: "20px"
  numeral-cell: "24px"
  numeral-cell-mobile: "18px"
  grid-major: "48px"
  sheet-pad: "20px"
components:
  button:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    padding: "11px 14px"
  button-hover:
    backgroundColor: "{colors.construction-blue-wash}"
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    padding: "11px 14px"
  button-primary-hover:
    backgroundColor: "{colors.grey-6}"
  filter:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.grey-6}"
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    padding: "9px 12px"
  filter-active:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
  tab-active:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    typography: "{typography.label}"
    padding: "0 22px"
  category-chip:
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    padding: "5px 8px"
  sheet:
    backgroundColor: "{colors.paper}"
    rounded: "{rounded.none}"
    padding: "{spacing.sheet-pad}"
  day-cell-selected:
    backgroundColor: "{colors.construction-blue-wash}"
    textColor: "{colors.construction-blue-ink}"
---

# Design System: Bhayli Air (KHJ230)

## Overview

**Creative North Star: "The Construction Sheet"**

The dashboard is a drawing sheet laid over a blue construction grid, after Wim Crouwel's gridded type specimens. The grid is not texture: it is the layout armature, visible on the page ground, and the headline number is literally assembled from its cells. The selected day's AQI is a monumental numeral built cell by cell; the fifteen forecast days are fifteen equal grid columns whose bar height is the AQI on one fixed scale. Every panel is a sheet joined to its neighbours on shared 2px black rules.

The palette is engineering paper: white ground, faint blue construction lines, black ink and rules, one stepped grey ramp. Colour carries meaning only. Blue is the draughtsman's pencil (grid, selection, focus, the forecast line). Black is the active plane. The six CPCB category colours appear only where a category is being stated, always with its name. Density is that of a technical sheet: tight, ruled, tabular, legible across a room for the headline and on approach for detail.

The world refuses the KPI-card SaaS template: no floating rounded cards, no gutters between panels, no drop shadows, no decorative colour.

**Key Characteristics:**
- Visible two-level construction grid (48px major, 24px minor) on white as the literal armature.
- 24px module (half the major grid) governs layout and the numeral; 18px numeral cells on mobile.
- Monumental 5x7 cell numeral with straight strokes and 45-degree half-cell chamfers.
- 2px black rules; panels share edges, never float.
- Square corners everywhere; the only non-orthogonal geometry is the 45-degree slash and chamfer.
- Colour by meaning: blue for construction and selection, black for active, CPCB colours for category only.

## Colors

Engineering paper: white, blue construction lines, black ink, one grey ramp, and a regulated category palette held in reserve.

### Primary
- **Construction Blue** (construction-blue): the grid's own colour, brought forward for selection. Used for the selected day's underline, the focus ring (2px outline, 2px offset), text selection, the calibrated forecast line in charts, the single highlighted series or bar in non-AQI charts, the 45-degree slash on the brand and sheet heads, the disclosure plus, and hover affordance borders.
- **Construction Blue Ink** (construction-blue-ink): the text-safe blue for links, the selected day's value, tab hover, and blue labels in charts.
- **Construction Blue Wash** (construction-blue-wash): the selected/hovered day column, selected table row, secondary button hover, and the 80 % forecast range band.

### Secondary (regulatory, meaning only)
CPCB National AQI category colours, used exactly as the regulator defines them: **Good** (cpcb-good, white label), **Satisfactory** (cpcb-satisfactory), **Moderate** (cpcb-moderate), **Poor** (cpcb-poor), **Very Poor** (cpcb-very-poor, white label), **Severe** (cpcb-severe, white label). Ink-on-fill pairs are fixed per category: ink on the three light categories, white on Good, Very Poor and Severe. They fill forecast bars, the category plane beside the numeral, category chips, and (at 35 % opacity) the pollutant sub-index scale track.

### Neutral
- **Paper** (paper): page ground beneath the grid and the fill of every sheet.
- **Grid Major / Grid Minor** (grid-major, grid-minor): the 48px and 24px construction lines on the page ground; grid-major alone forms the numeral cell grid in the hero.
- **Grey 1** (grey-1): table-row hover, disabled button fill, scrollbar track.
- **Grey 2** (grey-2): quiet dividers between table rows and list items, day-column hairlines, chart gridlines.
- **Grey 3** (grey-3): quiet 1px rules, dashed band lines, inactive filter borders; a mid step in grey charts.
- **Grey 4** (grey-4): major band line, disabled text, a chart series step.
- **Grey 5** (grey-5): secondary text, notes, axis labels, field labels.
- **Grey 6** (grey-6): tab text, primary button hover.
- **Ink** (ink): all primary text, every 2px rule, the numeral cells, bar outlines and whiskers, the active tab and primary button plane.

### Named Rules
**The Earned Accent Rule.** The one coloured plane on a view is the CPCB category colour, and it appears only where a category is stated, always with its name in the same element. A category colour never decorates, never codes a non-AQI series, and never appears without its label.

**The Pencil Rule.** Blue belongs to the construction layer: grid, selection, focus, the forecast line, the slash. It is never a fill for a primary action; the active plane is black.

**The Grey-Plus-One Rule.** Non-AQI charts are drawn in the grey ramp with at most one blue highlight (the subject, such as Bhayli among areas, or electric among fuels).

## Typography

**Display Font:** Chakra Petch 500/600/700 (with Archivo, sans-serif), self-hosted.
**Body Font:** Archivo variable 100–900 (with system-ui, sans-serif), self-hosted.
**Label Font:** Chakra Petch caps with wide tracking; numbers in tables and body take Archivo tabular figures.

**Character:** Chakra Petch's squared, chamfered capitals echo the numeral's 45-degree cuts and read as stencilled drafting lettering; Archivo is the plain, tabular text that carries the data.

### Hierarchy
- **Display** (700, clamp(40px, 5vw, 76px), 0.95, uppercase): page titles on secondary views (Live stations, Drivers & hotspots, Data sources & EDA). 40px on mobile.
- **Headline** (600, clamp(30px, 2.8vw, 42px), 1): the selected day's date above the numeral.
- **Readout** (700, clamp(28px, 2.6vw, 40px), 1): summary figures in the readout strip.
- **Title** (600, 18px, 0.06em, uppercase): sheet heads and the 15-day panel head.
- **Body** (400, 16px, 1.5, tabular): running text; prose capped at 70ch, page intros at 62ch.
- **Small** (400, 13px): notes, legends, footers, sources.
- **Label** (600, 12–15px, 0.05–0.08em, uppercase): buttons, tabs (15px), filters, chips, table heads (12px), field labels (13px).

### Named Rules
**The Tabular Rule.** All figures are tabular (Archivo tnum on the body; Chakra Petch for emphasised values), so columns of AQI and dates align on the grid.

**The No-Mono Rule.** The direction promised mono labels; no mono face ships. Labels are Chakra Petch caps with tracking, and numerals are tabular Archivo. Do not introduce a monospace face to satisfy the original promise.

## Layout

The page ground carries a visible two-level construction grid: 1px grid-major lines every 48px and 1px grid-minor lines every 24px. The layout module (cell) is 24px, half the major grid, so three numeral digits (5 cells wide, one cell gap) fit the hero column; on screens up to 760px the module drops to 20px and numeral cells to 18px.

Content sits in a centred column (max 1480px) padded one cell top and 1.5 cells at the sides. Views are stacks of sheets: each sheet is a 2px-ruled box, and consecutive sheets, splits and readout strips overlap by -2px so neighbours share a single rule. Splits are 2- or 3-column grids with no gap; the second sheet drops its left rule. Sheet heads pad 14px 20px over a quiet 1px rule; sheet bodies pad 20px.

The forecast hero is a 5:8 two-column grid (day panel, minimum 380px; fifteen-day panel). The day panel carries its own 24px cell grid behind the numeral. The fifteen-day panel is a grid of a 44px scale gutter plus fifteen equal columns; a heavy 3px seam marks the split between validated days 1–7 and seasonal-guidance days 8–15, and a halves strip below repeats the split at 7fr : 8fr. Time axes are strictly proportional to calendar days.

At 1180px the hero and station panels stack, three-way splits go to two, and the topbar status block drops. At 760px every split, readout strip and category plane goes single-column, the topbar stacks, the day cells narrow to a 30px gutter with 9–11px labels, wide charts scroll horizontally (min 560–760px), and data tables restack as label-prefixed blocks.

### Named Rules
**The Shared-Rule Rule.** Panels join edge to edge on one shared 2px rule. No gutters between sheets, no floating cards. The only gapped grid is the EDA figure gallery (one cell gap, quiet 1px borders).

**The Proportional-Time Rule.** Any time axis spaces days by calendar distance, never by index of available data.

## Elevation & Depth

Flat. Depth is never simulated; hierarchy comes from rule weight (2px ink rule over 1px grey-3 quiet rule over 1px grey-2 hairline) and from the black active plane. The only shadows in the build are inset rule devices: the selected day's 4px blue underline and today's 3px black underline. The zoom dialog backdrop is ink at 72 % opacity.

### Named Rules
**The Ruled-Not-Raised Rule.** No drop shadows. Emphasis is a heavier rule, a black plane or a blue underline.

## Shapes

Square corners throughout (0px radius): sheets, buttons, chips, filters, status dots, chart markers (6px squares), the map's forecast point. The one non-orthogonal geometry is 45 degrees: the half-cell chamfers on the numeral, the blue slash on the brand mark and at the right end of every sheet head, and the parallelogram (10px slant) behind the active tab. Seasonal-guidance bars carry 135-degree hatching (1px ink at 28 % every 6px), which encodes data meaning, not decoration.

## Components

### Buttons
Drafting-board controls: ruled, square, capitalised.
- **Shape:** square (0px), 2px ink border.
- **Default:** paper fill, ink label in Chakra Petch 600 14px caps, 0.06em tracking, 11px 14px padding, 12px gap to an inline stroked SVG arrow.
- **Primary:** ink plane with white label; hover lifts to grey-6.
- **Hover / Focus:** default hover fills construction-blue-wash; focus is the global 2px blue outline at 2px offset.
- **Disabled:** grey-3 border, grey-4 label, grey-1 fill.
- **Keyboard hint:** 12px Archivo in a 1px grey-3 box, beside the day stepper.

### Chips
- **Category chip:** Chakra Petch 600 12px caps, 1.5px ink border, filled with the CPCB category colour and its fixed ink; reads "No data" on paper when absent.
- **Filter:** 1.5px grey-3 border on paper, blue border on hover; pressed becomes the ink plane with white label.

### Cards / Containers (Sheets)
- **Corner Style:** square (0px).
- **Background:** paper over the grid.
- **Shadow Strategy:** none (see Elevation & Depth).
- **Border:** 2px ink, shared with neighbours.
- **Head:** title in Title style over a 1px grey-3 rule, an optional grey-5 13px note at right, and the 22px blue 45-degree slash at the far right.
- **Internal Padding:** 20px.

### Navigation
A sticky topbar on paper with a 2px ink bottom rule, three ruled compartments: brand (Chakra Petch 700 22px with a 12px grey-5 tracked subline and the blue slash), tabs, and a status block (13px, grey-5, bold ink values). Tabs are Chakra Petch 600 15px caps in grey-6; hover turns blue-ink; the current tab is white on a black parallelogram. On mobile the brand stacks above horizontally scrolling 13px tabs.

### Tables
Chakra Petch 12px caps grey-5 heads over a 2px ink rule; 14px Archivo rows on grey-2 hairlines; numbers right-aligned. Hover grey-1; selected row blue-wash; a 3px ink rule marks the validated/guidance seam; guidance rows are grey-5.

### Grid-Built Numeral (signature)
The headline AQI is drawn on the cell grid, not typeset. Each digit is a 5x7 grid of ink cells at the numeral module, with one empty cell between digits. Strokes are straight; corners turn with 45-degree half-cell chamfers (triangular clip of a single cell), never staircases. When the selected day changes, cells rebuild in reading order: each cell fades and scales from 0.4 to 1 (300ms opacity, 380ms transform, cubic-bezier(.16, 1, .3, 1)), staggered 9ms per cell plus 40ms per digit. The numeral always carries an accessible label stating the value and category. A smaller instance (11–16px cells) heads the live station panel.

### Category Plane
Beside the numeral: a 2px ink-ruled two-part block. The left part is the CPCB category name (Chakra Petch 700 22px caps) on its category fill; the right part lists the 80 % range, PM2.5 and weather in 15px on paper. This is the view's one coloured plane.

### Fifteen-Day Cells
Fifteen equal columns, 1px grey-2 dividers. Each holds a category-filled bar (1.5px ink outline, 18 % side inset) with an ink whisker for the 80 % range and its value above in Chakra Petch 600 14px. Hover is blue-wash; the selected day is blue-wash with a 4px blue bottom underline and blue-ink value. Past days dim to 45 % with struck date; today is marked by a 3px black underline and the word "Today". Days 8–15 are hatched. Arrow keys step the selection.

### Charts
Inline SVG. 12px Archivo grey-5 text, grey-2 gridlines, a 1.5px ink baseline. Observed series in ink, forecast in 3px blue, 80 % range as a blue-wash band, reference lines dashed (5 4). Bar charts outline in ink and use the grey ramp with one blue subject; AQI bar charts use category fills. Legends are 18x3 swatches or 12px ruled boxes in 13px grey-5.

## Do's and Don'ts

### Do:
- **Do** keep the 48px/24px construction grid visible on the page ground, and size the layout and the numeral from the 24px cell (18px numeral cells on mobile).
- **Do** build headline numbers from grid cells with straight strokes and 45-degree half-cell chamfers.
- **Do** join panels on shared 2px ink rules with -2px overlap.
- **Do** pair every CPCB category colour with its category name in the same element.
- **Do** reserve blue for grid, selection, focus, the forecast line and the slash; make active and primary states the black plane.
- **Do** draw non-AQI charts in the grey ramp with one blue highlight.
- **Do** hatch seasonal-guidance days 8–15 and mark the day-7 seam with a 3px ink rule.
- **Do** space time axes by calendar days, mark today with a black underline and "Today", and dim and strike past days.
- **Do** honour reduced motion: cell rebuild and all transitions drop to 0ms.

### Don't:
- **Don't** float cards with gutters, radius or drop shadows.
- **Don't** use a CPCB category colour for anything but category meaning, or show one without its label.
- **Don't** fill a primary button or active state with blue.
- **Don't** render the numeral with staircase diagonals or as a typeset font.
- **Don't** introduce a monospace face; labels are Chakra Petch caps, figures are tabular Archivo.
- **Don't** use gradients except to draw grid lines, hatching or the CPCB scale track.
