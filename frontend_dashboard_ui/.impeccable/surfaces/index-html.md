---
version: 1
slug: "index-html"
primary_target: "index.html"
related_targets: []
---

# Surface: KHJ230 AQI dashboard (index)
Mode: operate. Audience: KHJ230 team, faculty, college officials; laptop on a table at a college exhibition; always driven by a team member; read-only. Sections: live 15-day forecast, live stations and sources (data.gov.in CPCB now, user API later), drivers and hotspots, data sources and EDA.

## Direction contract
THESIS: The forecast is built on a visible construction grid. Today's AQI is a monumental numeral assembled cell by cell, and the 15 days are equal grid cells whose height is the AQI. It refuses the KPI-card SaaS template.
OWN-WORLD:
- White ground with a faint blue construction grid (48 px cells) as the literal layout armature.
- Black type and 2 px black rules.
- One accent plane earned by the CPCB category colour.
- Neutral grotesk UI with mono labels.
- One stepped grey ramp.
STORY: A visitor sees tomorrow's AQI and category from across the table, scans 15 days split into validated days 1–7 and guidance days 8–15, then drills into the live station, drivers and data. They believe it because sources and dates are always visible.
FIRST VIEWPORT:
- Top bar with the product name and tabs (Forecast, Live, Drivers, Data & EDA).
- Left: grid-built numeral of tomorrow's AQI with the category and range box.
- Right: 15 day cells on a fixed 0–300 scale, with a hard seam after day 7.
- Below: three boxes (validated range, guidance range, live CPCB).
FORM: Wim Crouwel gridded type specimen (challenger, catalog crouwel-grid-specimen, chosen over assigned candidate 3). seed:853f3c3b99a0ad7b. Signature interaction: the numeral rebuilds cell by cell when the selected day changes; arrow keys step days. Raises kept: hard halves, one fixed scale, time strictly proportional, one stepped grey ramp, keyboard day-stepping.
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
