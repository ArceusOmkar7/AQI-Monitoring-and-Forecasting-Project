# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack
Delegated (the stack question was left unanswered). Chosen: a small **FastAPI** (Python) server that serves the dashboard and reads the existing pipeline outputs read-only, plus a **static HTML/CSS/JavaScript** frontend with no build step. Reasons:
- FastAPI is already installed in the project's Python environment.
- No Node.js toolchain is needed.
- It starts with one command, which suits an exhibition laptop.
- The backend contract stays in Python, next to the model.

All code lives in `frontend_dashboard_ui/`. Nothing outside that folder is modified.

## Users
- **Project team (KHJ230):** demonstrate and explain the system.
- **Faculty:** Ms. Ujwala Petigara, Mr. Humayd Shaikh.
- **College officials:** reviewing the project.
- **College exhibition visitors:** shown the system by the team.

The job: understand at a glance what Bhayli's air quality will be over the next 15 days, why, where the evidence comes from, and how trustworthy it is.

## Product Purpose
A dashboard for the KHJ230 "AI-Based Air Pollution Monitoring, Prediction & Environmental Remedy" system. It presents four things:
1. The live, CPCB-calibrated 15-day AQI and PM2.5 forecast for Bhayli, Vadodara.
2. The pollution drivers and hotspots around Bhayli.
3. The data sources and exploratory analysis behind the model.
4. Real-time station data.

**Success:** a reviewer or visitor leaves understanding the forecast, its uncertainty and its evidence, and the team can demo it reliably.

## Positioning
- **Two-stage system:** a 15-day LightGBM forecaster trained on 4.4 years of CAMS/ERA5 data, calibrated (MOS) to the official CPCB ground station.
- **Honest skill reporting:** validated days 1–7, seasonal guidance for days 8–15.
- **Local evidence:** Bhayli is Vadodara's #1 GujRERA construction hotspot.
- **Indian official sources wherever possible:** CPCB, IMD, ISRO Bhuvan, data.gov.in.

## Operating Context
- Shown on a laptop or projector at a college exhibition, and in faculty reviews.
- The data comes from the backend pipeline's output files:
  - `06_forecast/outputs`;
  - `data/processed`;
  - `03_eda`, `05_modeling`, `07_ground_truth_validation`, `08_calibrated_forecast` and `09_drivers_and_hotspots` results.
- The pipeline is run by the team (`run_pipeline.py`, `06_forecast/forecast_next_15_days.py --refresh`).
- The network at the exhibition may be unreliable: the dashboard must work fully offline from local outputs, and live calls must fail gracefully.

## Capabilities and Constraints
- **Read-only by default:** the dashboard never modifies backend files. Triggering a forecast refresh is opt-in only.
- **Real-time data:**
  - **Now:** the CPCB Bapunagar station via the data.gov.in feed already used by the backend (`fetch_ground_live_cpcb.py` snapshot log).
  - **Later:** the user will supply another API. The dashboard must have a clear, configurable slot for it (stations and sources).
- **Out of scope:** model-performance deep dives were not selected as a section. Forecast confidence and validation essentials appear inside the forecast and data sections.
- **Terminology:** CPCB NAQI categories (Good, Satisfactory, Moderate, Poor, Very Poor, Severe); "stage 1" / "stage 2 (MOS calibration)"; horizons h = 1–15; "validated (≤ 7 d)" vs "seasonal guidance (> 7 d)".

## Brand Commitments
- Project code **KHJ230**.
- School of Engineering and Technology (Navrachana University) project context.
- CPCB AQI category colours are a regulatory convention for category meaning.
- No logo assets are provided.

## Evidence on Hand
All real data comes from the pipeline outputs:
- the 15-day forecast CSV;
- the ground daily AQI;
- the CAMS daily table;
- 20 EDA figures plus `key_findings.json`;
- calibration and validation results;
- `evidence.json` (construction, traffic, fires, land use, roads/industry, tenders);
- dataset metadata.

There are no testimonials, user counts or external endorsements, and none may be invented.

## Product Principles
1. **Truth before polish.** Every number on screen comes from a pipeline output, with its source and date visible.
2. **Uncertainty is part of the answer.** Show 80 % ranges and validated vs seasonal-guidance horizons, never a bare number.
3. **Readable across a room.** The headline forecast must be legible on a projector, with detail available on approach.
4. **Works offline, degrades honestly.** Missing or stale data is labelled, never faked.
5. **Indian official sources are named.** CPCB, IMD, ISRO and data.gov.in provenance is visible.

## Accessibility & Inclusion
- Projector and exhibition use: high contrast, large type for key figures.
- AQI categories must not rely on colour alone (always paired with labels).
