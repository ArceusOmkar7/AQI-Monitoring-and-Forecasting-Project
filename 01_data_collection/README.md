# Phase 1: Data Collection

**Goal:** collect reliable, public and reproducible data for daily AQI forecasting at **Bhayli, Vadodara (22.2905° N, 73.1270° E)**.

The coordinates are the OpenStreetMap (Nominatim) centroid of the Bhayli locality. Every download is scripted, so the dataset can be rebuilt or extended at any time. Raw files go to `data/raw/` and are never edited by hand.

## 1. Scripts in this folder

| Script | What it downloads | Output folder |
|---|---|---|
| `fetch_air_quality.py` | Hourly PM2.5, PM10, NO₂, SO₂, O₃, CO, dust and aerosol optical depth (AOD) from CAMS | `data/raw/air_quality_cams/` |
| `fetch_weather.py` | Hourly ERA5 weather (10 variables): the model's weather features | `data/raw/weather_era5/` |
| `fetch_imd_gridded.py` | **IMD** (India Meteorological Department, Pune) gridded daily rainfall and max/min temperature at Bhayli. This is the official Indian cross-check of ERA5. | `data/raw/weather_imd_gridded/` |
| `fetch_fires_bhuvan.py` | **ISRO Bhuvan** (NRSC) active-fire detections (JPSS-1 VIIRS, 375 m) within 100 km of Bhayli. Resumable. | `data/raw/fires_isro_bhuvan/` |
| `build_calendar.py` | Festival dates that change emissions (Diwali, Holi, Navratri, Uttarayan) | `data/raw/calendar/` |
| `fetch_ground_openaq.py` *(phase 7)* | **CPCB ground measurements** from the Bapunagar station in Vadodara, at 15-minute resolution, from the OpenAQ public S3 archive. No key is needed. Downloads are incremental. | `data/raw/ground_cpcb_openaq/` |
| `fetch_ground_live_cpcb.py` *(phase 8)* | **CPCB real-time AQI feed** for Vadodara from data.gov.in (Government of India open data). One snapshot per run, logged so that a history builds up. | `data/raw/ground_cpcb_live/` |

> **Source change (14 Dec 2026):** NASA POWER was replaced by **IMD gridded data**, and NASA FIRMS by **ISRO Bhuvan fire alerts**. Neither was a feature of the deployed model, so forecast accuracy is unchanged; this was verified by retraining in phase 5. The old files are kept in `_superseded/`.

**Team data pack (added later):** `my_datasets/` holds the team's files and is read in place, never modified:
- CPCB bulletins and NAMP annual data;
- Bapunagar and Nandesari station data;
- Vahan vehicle registrations;
- GujRERA projects (team list and your own file);
- VMC tenders;
- Earth Engine satellite layers;
- OSM roads and industry;
- ERA5 with boundary-layer height.

These are used in phases 7–9. See `07_ground_truth_validation/README.md` for the quality checks.

Run them all with `python run_pipeline.py`, or run each one on its own. Shared settings (coordinates, dates, radii) are in `common/config.py`.

## 2. Data sources and why each is trustworthy

| Data | Provider (authority) | Access | Resolution | Period collected |
|---|---|---|---|---|
| **Pollutant concentrations** (target) | **CAMS**, the Copernicus Atmosphere Monitoring Service, operated by ECMWF for the European Union. Served through the Open-Meteo Air Quality API. | Free, no key | ~0.4° (~45 km) grid, hourly | 2022-08-05 → 2026-12-13 |
| **Weather** (main features) | **ERA5 / ERA5-Land reanalysis** from ECMWF, Copernicus Climate Change Service. Served through the Open-Meteo Historical Weather API. | Free, no key | 0.25° / 0.1°, hourly | 2022-08-05 → 2026-12-13 |
| **Weather cross-check** | **IMD gridded data** (India Meteorological Department, Pune), via the `imdlib` package | Free, no key | Rainfall 0.25°; temperature 1.0° (final archive 2022–2025) and 0.5° (real-time product 2026); daily | 2022-08-05 → 2026-12-13 |
| **Fires** (biomass and waste burning) | **ISRO Bhuvan Disaster Services** (NRSC, Department of Space). Satellite passes are received and processed at NRSC's ground station. | Free, no key, one request per date | JPSS-1 (NOAA-20) VIIRS 375 m point detections | 2019 → 2026 (the archive starts in January 2019) |
| **Ground AQI (calibration)** | **CPCB** Bapunagar CAAQMS: history via the OpenAQ archive, live via the data.gov.in real-time feed | Free; data.gov.in needs a free API key for regular use | Hourly / 24-hour sub-index | 2026-01-30 → today |
| **Weather forecasts** (for deployment and realistic testing) | Open-Meteo Forecast and Previous-Runs APIs (ECMWF IFS / NOAA GFS blend) | Free, no key | Hourly, 16 days ahead | archived runs for 2026 |
| **Festival calendar** | Government of India / Gujarat public-holiday lists | Manual | Daily | 2022 → 2027 |

### Why CAMS is the AQI source
Bhayli has **no CPCB monitoring station**. Ground data for Vadodara needs either an API key (OpenAQ v3) or captcha-protected portals (CPCB CCR), and CPCB station histories have large gaps. CAMS is a different kind of source:
- It is the official European Union atmospheric-composition service.
- It assimilates satellite observations (aerosol optical depth, NO₂, O₃, CO).
- It covers every hour with no gaps.
- It is available for any coordinate, including Bhayli.

Its limitation is that it represents a **~45 km grid cell** (Vadodara and its surroundings), not a single street. CAMS global data in Open-Meteo starts on **2022-08-04**, which sets the start of the dataset. See the "Limitations" section of the root `README.md` for how this affects the absolute AQI level.

## 3. Mapping of the team's proposed parameters

> **Update after the team data pack (phases 7–9):**
> - **Ground AQI:** CPCB Bapunagar data now provides ground truth, and the forecast is calibrated to it.
> - **Tested as forecaster features (no gain, see `09_drivers_and_hotspots`):** GujRERA (#2), vehicles (#10), NDVI (#3) and boundary-layer height.
> - **Used as evidence for the remedy module:** tenders (#1), RERA (#2), satellite land cover (#3), population (#6), OSM industry (#7), fires (#9) and vehicles (#10).
> - **CPCB 2017–2021 (#4):** the NAMP annual data in the pack is used for the long-term level check.
>
> The table below records the original decisions.

| # | Parameter proposed by the team | Decision | Reason |
|---|---|---|---|
| 1 | Government tenders (VMC) | **Not in the daily model.** Use in the hotspot and remedy module. | Tenders are irregular events with no daily time series. With one location and ~4 years of data, a model cannot learn their effect on daily AQI. Tender locations and dates are, however, the best evidence of construction-dust sources around Bhayli. **Your VMC tender file is needed.** |
| 2 | Residential development (GujRERA) | **Not in the daily model now.** Candidate monthly feature for PM10. | It can be turned into "number of active construction projects within 3–5 km of Bhayli per month" and tested as a slow-moving dust feature. **Your GujRERA file is needed.** |
| 3 | Satellite images for deforestation | **Deferred to the remedy and green-cover module** | Green cover changes over years, not days. The NDVI service (ORNL DAAC MODIS) was unreachable during collection. Recommended next: Sentinel-2 NDVI from Copernicus Data Space for 2017–2026. |
| 4 | AQI over past years | **Used. This is the target.** | CAMS hourly pollutants from 2022-08 to 2026-12, converted to CPCB AQI. Your CPCB 2017–2021 data is useful for checking absolute levels (see the root README). |
| 5 | Weather patterns and geology | **Weather: used.** It is the strongest driver. **Geology: not used.** | Weather controls dispersion: wind, humidity, rain, temperature inversions. Geology and terrain are constant for a single site (flat alluvial plain, ~35 m elevation), so they add no information to a single-site time series. |
| 6 | Population count | **Not in the daily model** | Static, or a census figure once a decade. It cannot explain day-to-day changes. It is used for exposure and impact in the remedy module. |
| 7 | Industrial emissions | **Captured indirectly** | NO₂, SO₂ and CO from CAMS already include the emission inventory (CAMS-GLOB-ANT), which covers the GIDC estates and the refinery. Point-source inventories are annual and static. |
| 8 | Radius of target area | **Defined scientifically** | There are three scales: the CAMS cell (~45 km), the ERA5 cell (~25 km), and fire rings of **25 km** (local) and **100 km** (regional airshed). 100 km is about one day of transport at a typical winter wind of 1–2 m/s (86–173 km/day). See `common/config.py`. |
| 9 | Waste burning | **Used as satellite fire counts in an ablation test** | ISRO Bhuvan fire alerts detect open burning, including crop residue and large waste fires. They are counted within 25 km and 100 km. The fire features add no forecast skill (phase 5), so they are used as remedy evidence. Unlike the public NASA archive, Bhuvan also covers 2026. |
| 10 | Vehicle count (RTO) | **Not used** | The Vahan dashboard has no open API, and registrations are a cumulative, near-linear trend that is indistinguishable from the time trend over 4 years. Traffic is captured indirectly by the NO₂/CO features and the weekday/weekend feature. |

## 4. Files produced

```
data/raw/
├── air_quality_cams/        cams_hourly_2022..2026.csv  (38,208 hourly rows), metadata.json
├── weather_era5/            era5_hourly_2022..2026.csv  (38,208 hourly rows), metadata.json
├── weather_imd_gridded/     {rain,tmax,tmin}/<year>.grd (IMD archive), realtime/*.grd, imd_daily_bhayli.csv, metadata.json
├── fires_isro_bhuvan/       bhuvan_fires_bhayli100km.csv (points), bhuvan_daily_coverage.csv, download_log.txt
├── ground_cpcb_openaq/      bapunagar/<YYYYMMDD>.csv.gz, bapunagar_hourly.csv
├── ground_cpcb_live/        vadodara_snapshots.csv (CPCB real-time feed log)
├── weather_forecast_archive/ forecast_issued_{1..7}d_before.csv  (real forecasts for 2026)
├── weather_forecast_live/   weather_forecast_issued_<date>.csv   (live 16-day forecasts)
└── calendar/                festivals.csv
```

## 5. Problems found and how they were handled
- **CAMS has no data before 2022-08-04.** The dataset starts on 2022-08-05 (about 4.4 years, 1,592 days).
- **Bhuvan returns one satellite per date** (JPSS-1/NOAA-20), whereas NASA FIRMS combined S-NPP and MODIS, so Bhuvan gives fewer detections per day. Only the 375 m product is counted; the 750 m points are the same fires at coarser resolution. Days with no Bhuvan data anywhere in India are marked "unknown" (NaN), not 0. Bhuvan has no fire-radiative-power value, so that feature was dropped.
- **IMD temperature resolution differs by period:** 1.0° in the final archive (2022–2025) and 0.5° in the real-time product (2026). The IMD server drops long requests, so real-time files are fetched month by month with retries.
- **The CPCB real-time feed publishes AQI sub-indices**, not concentrations. PM2.5 concentration is recovered by inverting the CPCB breakpoints.
- **Boundary-layer (mixing) height** is not in the free ERA5 archive. Daily temperature range, wind and radiation are used as stability proxies.
- **OpenAQ's API needs a key, but its public S3 archive does not.** The CPCB Bapunagar history is downloaded from the archive (phase 7).
