# Project Implementation Guide
## KHJ230: AI-Based Air Pollution Monitoring, Prediction & Environmental Remedy
### Part 1: 15-day AQI forecasting for Bhayli, Vadodara (complete record of the implementation)

> **What this document is.** This is a single, self-contained record of everything built in this project. It covers:
> - every dataset used, tested or rejected, and why;
> - every processing step and every chart, with what the data shows;
> - every model and the evidence for choosing it;
> - every check that was run and every bug found and fixed;
> - the known gaps (limitations).
>
> All numbers come from the files produced by the pipeline. The phase folders (`01_…` to `09_…`) each contain a `README.md` with further detail, scripts, figures and result tables.
>
> **Status as of 15 Dec 2026:** the pipeline is complete, verified, and produces a live 15-day forecast calibrated to CPCB ground data.

---

## Table of contents
1. [Project overview](#1-project-overview)
2. [Study area and spatial design](#2-study-area-and-spatial-design)
3. [System architecture](#3-system-architecture)
4. [Data sources: detailed profiles](#4-data-sources-detailed-profiles)
5. [Datasets tested, considered or rejected, and why](#5-datasets-tested-considered-or-rejected-and-why)
6. [The team's 10 proposed parameters: what happened to each](#6-the-teams-10-proposed-parameters-what-happened-to-each)
7. [Data preprocessing](#7-data-preprocessing)
8. [Exploratory data analysis: every chart explained](#8-exploratory-data-analysis-every-chart-explained)
9. [Feature engineering](#9-feature-engineering)
10. [Stage 1: the forecasting model](#10-stage-1-the-forecasting-model)
11. [Ground-truth validation](#11-ground-truth-validation)
12. [Stage 2: calibration to CPCB ground AQI](#12-stage-2-calibration-to-cpcb-ground-aqi)
13. [Drivers and hotspots (evidence for the remedy module)](#13-drivers-and-hotspots-evidence-for-the-remedy-module)
14. [The live 15-day forecast](#14-the-live-15-day-forecast)
15. [Quality assurance: checks run, bugs found and fixed](#15-quality-assurance-checks-run-bugs-found-and-fixed)
16. [Limitations and gaps](#16-limitations-and-gaps)
17. [Next steps](#17-next-steps)
18. [Appendices](#18-appendices)

---

## 1. Project overview

### 1.1 Problem statement (from the KHJ230 project sheet)
Air pollution harms health, ecosystems and urban life. KHJ230 asks for:
1. **Monitoring** air quality.
2. **Predicting** pollution trends.
3. **Recommending remedies** through an Environmental Remedy Recommendation Module (vehicle emissions, waste burning, construction dust, green cover).

The project runs from 07-12-2026 to 17-12-2026 (faculty: Ms. Ujwala Petigara; co-faculty: Mr. Humayd Shaikh). This guide covers the first deliverable: **the AQI forecasting model**. Section 13 covers the evidence prepared for the remedy module.

### 1.2 Requirements given by the team, and how each was met
| Requirement | How it was met |
|---|---|
| Region: Vadodara, focused on **Bhayli** | Every dataset is extracted at Bhayli's coordinates (22.2905° N, 73.1270° E) or within defined radii of it |
| Forecast **at least 15 days** ahead | 15 days, using one model per day ahead |
| Choose the parameters, collect the data, do EDA, choose and build the model, report accuracy and precision, train and test | Phases 1–5 and 7–8. Regression and CPCB-category metrics (accuracy, precision, recall, F1) are reported. |
| Structured folders, one per phase, with an explanatory `.md` in each | Folders `01`–`09`, each with a `README.md`; `data/`; `common/`; `_superseded/` |
| Reliable, legitimate, relevant data | Only official or scientific providers: CPCB, IMD, ISRO NRSC, ECMWF/Copernicus, Government of India open data, GujRERA, Vahan. Every dataset was quality-checked (section 15). |
| Use the team's datasets (GujRERA, VMC tenders, CPCB) | All were used (sections 4.10 and 13) |
| Prefer Indian data sources where possible | NASA POWER → **IMD**, NASA FIRMS → **ISRO Bhuvan**, ground AQI from **CPCB** (archive plus the **data.gov.in** live feed). ECMWF was kept because India has no open equivalent with forecasts. |

### 1.3 What was delivered (one paragraph)
A **two-stage forecasting system**:
- **Stage 1** is a LightGBM model, one per forecast day (1–15). It learns how weather, season and recent pollution drive AQI, from 4.4 years of CAMS atmospheric data.
- **Stage 2** is a small calibration model (MOS) that corrects stage 1's output to the AQI that **CPCB actually measures in Vadodara**. It uses the latest CPCB ground readings, live from data.gov.in when available.

The system issues a daily 15-day forecast of AQI and PM2.5 with 80 % uncertainty ranges and CPCB categories. It is supported by:
- a validated data pipeline;
- 20 EDA charts;
- a source-evidence package (construction, traffic, burning, land use) for the remedy module.

### 1.4 Headline results
| What | Result |
|---|---|
| Stage-1 accuracy on the CAMS scale (held-out year 2026, mean over 15 days, observed weather) | MAE **17.2** AQI points, R² **0.74**, category accuracy 83.7 %. Baselines: persistence MAE 30.6, climatology 24.2. |
| Stage-1 accuracy with **real** archived weather forecasts | MAE 15.5 (day 1), 19.2 (day 3), 21.1 (day 7) |
| **Delivered forecast vs CPCB ground AQI** (live-feed calibration, real weather forecasts, days 1–7) | MAE **17.1–18.3**. The uncalibrated forecast's MAE was 41–43. |
| Bias vs CPCB | from +28 AQI (uncalibrated) to ≈ 0 (calibrated) |
| CPCB category correct | 63 % → **74 %** |
| Ground PM2.5 (live-feed calibration, real forecasts) | MAE 9.5 µg/m³ (day 1), 11.0 (day 7). Uncalibrated: 17.0 / 18.2. |
| Current forecast (issued 13 Dec, run 15 Dec 2026) | AQI **105–117, Moderate**, every day from 14 to 28 Dec |

---

## 2. Study area and spatial design

| Item | Value | Source / reason |
|---|---|---|
| Target point | **Bhayli, Vadodara: 22.2905° N, 73.1270° E** | OpenStreetMap / Nominatim centroid of the Bhayli locality (bounding box 22.27–22.31 N, 73.11–73.15 E) |
| Bhayli PIN code | 391410 | Used to select GujRERA projects |
| CAMS grid point used | 22.30° N, 73.10° E (≈0.4° cell, ~45 km) | The data provider snaps to the nearest grid cell |
| ERA5 grid point used | 22.32° N, 73.15° E (≈3.5 km from Bhayli) | Same reason |
| Ground station (CPCB Bapunagar) | 22.3202° N, 73.2163° E, **9.8 km east of Bhayli** | Vadodara's only continuous CPCB station |
| Fire radii | **25 km** (local) and **100 km** (regional airshed) | 100 km ≈ one day of transport at a typical winter wind of 1–2 m/s (86–173 km/day). It covers Anand, Bharuch and Panchmahal. |
| Roads/industry analysis radii | 3, 5, 10 and 15 km | Neighbourhood scale (sections 13.4 and 13.5) |
| Terrain | Flat alluvial plain, elevation ≈35 m (range 4–72 m in the city box) | Copernicus DEM summary in the team pack. Constant, so not a model feature. |

**Scale caveat.** The model's inputs represent ~25–45 km cells, and the ground truth comes from a station 9.8 km away. The forecast therefore represents **Vadodara's city-level AQI as CPCB measures it**, not a Bhayli street-level value (see Limitations).

---

## 3. System architecture

### 3.1 Two-stage design
```
                 ┌──────────────────────── STAGE 1 (phase 5) ─────────────────────────┐
CAMS 2022-26 ───►│ 90 features: AQI history, pollutants, recent weather, calendar,    │
ERA5 2022-26 ───►│ target-day weather → LightGBM, one model per day ahead (h = 1..15)│──► CAMS-scale AQI / PM2.5
16-day NWP ─────►│                                                                    │
                 └────────────────────────────────────────────────────────────────────┘
                                                                 │
CPCB Bapunagar ground AQI ─────────────────────────────┐         ▼
 (live: data.gov.in, latency 0 d;                      ├──► STAGE 2 (phase 8): compact Ridge MOS ──► 15-day ground-scale
  archive: OpenAQ S3, latency 4 d)                     ┘     (stage-1 forecast + ground level)        AQI + PM2.5 + 80 % range
```

**Why two stages?**
- CAMS gives a long (4.4 years), gap-free history, so a 15-day model can be learned, but its absolute level is biased (section 11).
- CPCB ground data is the truth, but it covers only ~10 months, far too little to train a 15-day forecaster on its own.
- MOS (Model Output Statistics) is the standard operational way to combine the two: a model learns the *dynamics*, and a small statistical layer corrects it to observations.

### 3.2 Folder structure
```
Khoj 230 - AQI Monitoring and Predicting/
├── README.md                        overview, results, limitations
├── Project_Implementational_Guide.md  this document
├── run_pipeline.py                  runs every phase in order
├── requirements.txt                 pandas, numpy, requests, scikit-learn, lightgbm, xgboost, statsmodels, matplotlib, seaborn, joblib (+ imdlib)
├── common/                          code shared by all phases
│   ├── config.py      coordinates, radii, dates, train/valid/test split, paths, ground latency
│   ├── aqi.py         CPCB NAQI breakpoints, sub-index, inverse sub-index, AQI, category
│   ├── features.py    leak-free feature builder (training and live), festival flags
│   ├── ground.py      CPCB ground data: unit handling, CPCB averaging, live-feed parsing
│   ├── metrics.py     regression and CPCB-category metrics
│   └── http.py        download helper with retries
├── my_datasets/                     team-provided data (read-only)
├── data/raw/ and data/processed/    downloaded and cleaned data (see data/README.md)
├── 01_data_collection/              8 download scripts + README
├── 02_preprocessing/                hourly → daily, AQI, quality report
├── 03_eda/                          eda.py, 20 figures, tables
├── 04_feature_engineering/          feature catalog, example matrices
├── 05_modeling/                     stage-1 training, realistic-weather test, 30 models
├── 06_forecast/                     live 15-day forecast + outputs
├── 07_ground_truth_validation/      CPCB checks, CAMS vs ground
├── 08_calibrated_forecast/          stage-2 calibration (latency 0 d and 4 d)
├── 09_drivers_and_hotspots/         driver tests + remedy evidence
└── _superseded/                     NASA POWER / NASA FIRMS files (replaced, kept for traceability)
```

### 3.3 Pipeline order and run commands
| # | Script | Does |
|---|---|---|
| 1 | `01_data_collection/fetch_air_quality.py` | CAMS hourly pollutants |
| 2 | `01_data_collection/fetch_weather.py` | ERA5 hourly weather |
| 3 | `01_data_collection/fetch_imd_gridded.py` | IMD rainfall and temperature |
| 4 | `01_data_collection/fetch_fires_bhuvan.py` | ISRO Bhuvan fires (resumable) |
| 5 | `01_data_collection/build_calendar.py` | festival calendar |
| 6 | `01_data_collection/fetch_ground_openaq.py` | CPCB Bapunagar history |
| 7 | `01_data_collection/fetch_ground_live_cpcb.py` | CPCB live snapshot |
| 8 | `02_preprocessing/build_daily_dataset.py` | daily table + AQI |
| 9 | `03_eda/eda.py` | 20 charts |
| 10 | `04_feature_engineering/build_features.py` | feature catalog |
| 11 | `05_modeling/train_evaluate.py` | stage-1 training and tests |
| 12 | `05_modeling/realistic_weather_evaluation.py` | real-forecast test |
| 13 | `07_ground_truth_validation/validate_ground_truth.py` | ground checks |
| 14–15 | `08_calibrated_forecast/train_calibration.py --latency 4` / `--latency 0` | stage 2 |
| 16 | `09_drivers_and_hotspots/hotspot_analysis.py` | remedy evidence |
| 17 | `09_drivers_and_hotspots/driver_feature_tests.py` | driver ablations |
| 18 | `06_forecast/forecast_next_15_days.py` | live forecast |

```bash
pip install -r requirements.txt
python run_pipeline.py                                   # full rebuild: ~1 h (first Bhuvan download ~1.5 h more)
python run_pipeline.py --skip-download                   # rebuild from saved data
python 06_forecast/forecast_next_15_days.py --refresh    # daily operational forecast
```

### 3.4 Implementation timeline (decision log)
| Step | What was done | Why |
|---|---|---|
| 1 | Read the project sheet; listed the objectives | Scope |
| 2 | Tested data access. CAMS history in Open-Meteo starts **2022-08-04**. OpenAQ API needs a key. The ORNL MODIS NDVI service was unreachable. ERA5 boundary-layer height was not in the free archive. | Decided what was feasible |
| 3 | Built phases 1–6 on CAMS + ERA5 (+ NASA POWER / FIRMS) | First complete forecaster |
| 4 | Found the CAMS AQI is O₃-dominated (97 % of days). Flagged it as a likely bias and also modelled PM2.5. | Honest reporting |
| 5 | Measured real-forecast skill with archived weather forecasts (leads 1–7) | The observed-weather score is an upper bound |
| 6 | The team supplied a data pack containing CPCB Bapunagar 2026 ground data. Verified it, built phase 7, and found the CAMS biases. | Ground truth |
| 7 | Built phase 8 (MOS calibration). Rejected larger models that overfit; chose the compact Ridge. | Robust under strict forward testing |
| 8 | Built phase 9 (driver tests + hotspots) from the team pack and your RERA file | Remedy evidence |
| 9 | You asked for Indian sources: NASA POWER → IMD, NASA FIRMS → ISRO Bhuvan; added the CPCB data.gov.in live feed (latency 0) | Indian provenance; the live feed improves days 1–5 |
| 10 | Reran everything. **Deployed models identical** before and after the swap. | Proof the swap didn't cost accuracy |
| 11 | Strict EDA review: fixed the STL, the climatology-line leak, and readability; added 5 charts for the new datasets | Chart correctness |

---

## 4. Data sources: detailed profiles

Each profile gives: **background**, **provider and legitimacy**, **access**, **resolution and period**, **variables**, **role**, **quality checks**, **why this source** (alternatives tested) and **known issues**.

### 4.1 CAMS atmospheric composition (stage-1 pollution history)
| Field | Detail |
|---|---|
| Background | The Copernicus Atmosphere Monitoring Service produces global analyses and forecasts of atmospheric composition. Its chemistry-transport model (IFS-COMPO) **assimilates satellite observations** (aerosol optical depth, NO₂, O₃, CO) and uses emission inventories (CAMS-GLOB-ANT) and satellite fire emissions (GFAS). |
| Provider / legitimacy | **ECMWF**, operating Copernicus for the **European Union**. An official, peer-reviewed, operational service used by environmental agencies worldwide. |
| Access | Open-Meteo Air Quality API (`air-quality-api.open-meteo.com`), domain `cams_global`. Free, no key. Script: `fetch_air_quality.py`. |
| Resolution / period | ~0.4° (~45 km) grid, hourly. **2022-08-05 → 2026-12-13** (38,208 hours, 1,592 days). Open-Meteo's CAMS global history begins on 2022-08-04, which was tested by requesting earlier dates; they return empty. |
| Variables | PM2.5, PM10, NO₂, SO₂, O₃, CO, dust, aerosol optical depth (µg/m³; CO converted to mg/m³) |
| Role | The **stage-1 training signal** (CPCB AQI computed from it), plus pollutant-lag features |
| Quality checks | 0 missing days after CPCB 75 % completeness. Compared against CPCB ground data in phase 7 (section 11). |
| Why this source | **It is the only source with a long, gap-free, hourly pollution history at Bhayli's location.** Bhayli has no monitor. Vadodara's CPCB continuous station only began in January 2026. Indian modelling systems (SAFAR, IITM's early-warning system) don't cover Vadodara or offer a downloadable history. Satellite AOD measures the whole air column, not ground concentrations. |
| Known issues | **Biased level:** PM10 is about ½ of ground, CO about ¼, O₃ ~18× ground. As a result, **O₃ sets the CAMS AQI on 97 % of days**, whereas the ground AQI is set by CO or PM. This is handled by stage-2 calibration. |

### 4.2 ERA5 reanalysis (weather features)
| Field | Detail |
|---|---|
| Background | ERA5 is ECMWF's fifth-generation global reanalysis: a physically consistent reconstruction of past weather that assimilates millions of observations a day. It is the scientific standard for historical weather. |
| Provider / legitimacy | **ECMWF**, Copernicus Climate Change Service (C3S, EU) |
| Access | Open-Meteo Historical Weather API (`archive-api.open-meteo.com`). Free, no key. Script: `fetch_weather.py`. |
| Resolution / period | 0.25° (ERA5) / 0.1° (ERA5-Land), hourly, 2022-08-05 → 2026-12-13 |
| Variables | temperature, RH, dew point, precipitation, surface pressure, cloud cover, wind speed and direction, gusts, shortwave radiation |
| Role | **Model features** (recent weather and target-day weather). Training uses ERA5; live forecasts use the matching ECMWF/GFS forecast (section 4.3). |
| Quality checks | Against **IMD**: r = 0.95 (Tmax), 0.97 (Tmin), 0.74 (daily rain), 91 % rain/no-rain agreement. Against the team's ERA5 at the city centre: r = 0.96 / 0.97 / 0.94. Against NASA POWER (before the swap): r = 0.95 temperature. |
| Why this source | It has **all** the needed variables at hourly resolution. Its forecast counterpart (ECMWF IFS) is available 16 days ahead, so the training and live inputs match. IMD's free gridded data has only rain and temperature, with a publication delay. NCMRWF's IMDAA-like products need registration and have no matching open forecast feed (pending test, section 17). |
| Known issues | ERA5 is ~33 % wetter than IMD (1,061 vs 800 mm/yr) and its nights are ~1 °C warmer. These biases are systematic, so the models absorb them. Boundary-layer height is not in the free archive; temperature range, wind and radiation are used as stability proxies. |

### 4.3 Numerical weather forecasts (NWP) for live forecasting and the realistic test
| Field | Detail |
|---|---|
| Background | Operational global weather models (ECMWF IFS, NOAA GFS), blended by Open-Meteo |
| Access | Open-Meteo Forecast API (16 days ahead) for live runs. Open-Meteo **Previous-Runs API** for forecasts actually issued 1–7 days earlier, archived for 2026 (`data/raw/weather_forecast_archive/`). |
| Role | Fills the target-day weather features at inference, and provides an **honest re-test** of stage 1 and stage 2 with real forecasts |
| Checks | Forecast skill vs observed, by lead: temperature MAE 0.34 → 0.82 °C (r 0.99 → 0.96) from day 1 to day 7; RH MAE 2.6 → 5.9 %; wind MAE 0.23 → 0.57 m/s (r 0.95 → 0.77); rain r 0.86 → 0.73 |
| Known issues | Archived forecasts exist only for leads up to 7 days, so days 8–15 can't be validated with real forecasts |

### 4.4 IMD gridded rainfall and temperature (official Indian weather check)
| Field | Detail |
|---|---|
| Background | IMD Pune's gridded daily datasets are interpolated from IMD's national rain-gauge and temperature station network. They are India's reference climate datasets. |
| Provider / legitimacy | **India Meteorological Department**, Ministry of Earth Sciences, Government of India (imdpune.gov.in) |
| Access | `imdlib` Python package (v0.4.0) → IMD Pune servers. Script: `fetch_imd_gridded.py`. Values interpolated bilinearly to Bhayli. |
| Products / period | Final quality-controlled archive 2022–2025: rain 0.25°, temperature 1.0°. Real-time product 2026: rain 0.25°, temperature 0.5°. 2022-08-05 → 2026-12-13; 1,588 rain days and 1,592 temperature days. |
| Role | **Independent official check of ERA5** (EDA charts 15, 17, 18), and rain classes for the washout analysis |
| Quality checks | **Rainfall date convention** confirmed empirically: IMD rain for date D is the 24 hours *ending* 08:30 IST on D (r = 0.74 with ERA5, against 0.58 for the calendar day and 0.51 for the 24 h starting 08:30) |
| Why this source | It replaced NASA POWER at your request, as the official Indian reference. NASA POWER is a NASA reanalysis product; IMD is built from Indian ground stations. |
| Known issues | The temperature grid is coarse (1.0°) up to 2025, so the yearly Tmin bias varies (+0.3 to +1.7 °C). The real-time product (2026) is less quality-controlled. The IMD server drops long requests, so data is fetched month by month. Not a model feature, so accuracy is unaffected. |

### 4.5 ISRO Bhuvan active-fire alerts (open burning)
| Field | Detail |
|---|---|
| Background | NRSC receives satellite passes at its Shadnagar ground station and publishes active-fire locations through Bhuvan Disaster Services ("Forest Fire" alerts) |
| Provider / legitimacy | **ISRO / NRSC**, Department of Space, Government of India |
| Access | Per-date service (`createkml_forestfirecurr.php`) returning a KML of points. Script: `fetch_fires_bhuvan.py`. Resumable, 4 parallel requests, re-checks recent empty days. 3,119 dates were requested. |
| Product | JPSS-1 (NOAA-20) VIIRS. **Only the 375 m product is counted**; the 750 m points are the same fires at coarser resolution and would double count. |
| Period | **2018-12-19 → 2026-11-29**: 2,872 days with data, 97–99 % of days each year. Bhuvan hadn't yet published later days; they are re-checked on each run. |
| Role | Fire counts within 25 and 100 km (EDA charts 11 and 16, the fire ablation, remedy evidence) |
| Quality checks | Distance from Bhayli by year; India-wide daily totals; comparison with NASA FIRMS (before the swap) |
| Why this source | It replaced NASA FIRMS at your request. Bhuvan's agricultural-fire layer was also tested: it lists only the latest few satellite passes, with no history for Gujarat. |
| ⚠️ Known issues | **It is a forest-fire product.** Before 2025 the nearest detection to Bhayli was 21–37 km away every year; the median distance is ~80 km (Panchmahal/Narmada forests). From 2025 nearer, non-forest points appear (22 within 25 km in 2025, 68 in 2026). **Local crop and waste burning around Bhayli can't be measured, and year-to-year trends reflect product changes.** It covers one satellite (FIRMS combined S-NPP + MODIS) and has no fire-radiative-power value. Not a model feature, so forecast accuracy is unaffected. |

### 4.6 CPCB Bapunagar ground data: history (calibration target)
| Field | Detail |
|---|---|
| Background | Vadodara's only Continuous Ambient Air Quality Monitoring Station (CAAQMS), operated for CPCB/GPCB (Nexteng Enviro). **It is the station behind CPCB's official "Vadodara" daily AQI bulletin** (bulletin station count = 1). |
| Provider / legitimacy | **Central Pollution Control Board**, MoEFCC, Government of India. Mirrored unchanged by the OpenAQ open-data archive (location 6221294). |
| Access | OpenAQ public **AWS S3 archive** (no key, unlike the OpenAQ API). Script: `fetch_ground_openaq.py`, incremental. Data arrives with a ~3–4-day delay. |
| Resolution / period | 15-minute readings → hourly; **2026-01-30 → 2026-12-10**; 6,960 hours; **288 days with a valid AQI** |
| Variables | PM10, PM2.5, NO₂, SO₂, NO, NOx, CO, O₃, temperature, RH, wind |
| Role | **Ground truth** for stage-2 calibration and for validating CAMS |
| Quality checks | Our recomputed AQI vs the CPCB official bulletin: **r = 0.936, mean difference +1.8, MAE 6.8, same category on 86.1 %** of 245 days. It matches the team's file to within 0.9 points. Unit labels verified (section 7.6). |
| Known issues | **O₃ readings are implausibly low** (~6.5 µg/m³ 8-hour maximum), so the analyser is suspect. O₃ never sets the AQI, so this is harmless, but don't cite them. There are only ~10 months of data, at one station 9.8 km from Bhayli. |

### 4.7 CPCB real-time AQI feed (data.gov.in): live ground data
| Field | Detail |
|---|---|
| Provider / legitimacy | **CPCB / MoEFCC** via **data.gov.in** (Government of India Open Government Data platform), resource "Real time Air Quality Index from various locations" |
| Access | REST API with a key. Without `DATA_GOV_IN_API_KEY`, the public demo key from the documentation is used (rate-limited). Script: `fetch_ground_live_cpcb.py`, which logs snapshots. |
| Content | Per pollutant: min/max/avg over the last 24 hours. **The values are AQI sub-indices, not concentrations.** Evidence: CO "96" would be an impossible concentration, and PM2.5 > PM10 makes sense only as sub-indices. PM2.5 concentration is recovered by inverting the CPCB breakpoints. |
| Role | Removes the 4-day delay: the stage-2 "latency 0 d" model uses it, improving days 1–5 by 0.4–0.8 AQI MAE |
| Safety | If the feed fails (no key, throttled, offline), the script exits normally and the forecast falls back to the 4-day archive model (tested) |
| Known issues | **No history.** It must be logged daily; only 2 snapshots exist so far. A snapshot's 24-hour window is not exactly a calendar day (offset up to ~12 h). |

### 4.8 CPCB daily AQI bulletin (team pack)
| Field | Detail |
|---|---|
| Content | Official daily AQI and prominent pollutant for Vadodara (265 days, 31 Jan–25 Oct 2026), Nandesari, Ahmedabad (2017–2026), Ankleshwar, Gandhinagar |
| Role | **Validation** of the recomputed ground AQI (r = 0.94). It also showed the official prominent pollutant in Vadodara: CO 124 days, PM10 89, PM2.5 52, O₃ 0. |
| Not used for training | The other cities are a different airshed. Vadodara has fewer days than our own recomputation. |

### 4.9 CPCB NAMP annual data 2017–2021 (team pack)
| Field | Detail |
|---|---|
| Content | Annual means per manual NAMP station (SO₂, NO₂, PM10, PM2.5), 2017–2020 by station, 2021 city average |
| Role | **Long-term level check.** NAMP PM10 averaged 125.9 µg/m³ (2017–21), against CAMS 48.2 (2023–25) and ground 88.4 (2026). This shows the CAMS PM10 underestimate is long-standing. |
| Limitation | Annual only, and it doesn't overlap the CAMS years, so it can't calibrate day by day. The team pack notes the values were copied from published tables, so spot-check before citing. |

### 4.10 Driver datasets (team pack + your file)
| Dataset | Provider / legitimacy | Content | Use | Issues found |
|---|---|---|---|---|
| **GujRERA, your file** | Gujarat Real Estate Regulatory Authority (public registry) | 770 projects approved Apr 2023 – Dec 2026, with area names, addresses, work-start and possession dates | Construction hotspot ranking; Bhayli project pipeline | 149 projects have no area name |
| **GujRERA, team list** | Same | 2,956 projects, PIN code + start/end months, 2017–2026 | Active projects per month by PIN | Pre-2017 projects appear only if still ongoing |
| **Vahan** | Ministry of Road Transport & Highways (Vahan dashboard / India Data Portal) | Monthly new registrations at Vadodara RTO GJ6, by category and fuel, Jan 2017 – Sep 2026 | Traffic trend, EV/diesel share | **Fuel classes were renamed in 2024–25** ("Pure EV", "Petrol(E20)"); handled by keyword grouping |
| **VMC tenders** | nProcure (Gujarat e-procurement) | 347 awarded tenders, FY 2023-24 → 2026-27, with category, ward and zone | Civic-works context | No award date or value; only 10 road tenders |
| **Dynamic World** | Google / WRI, via Earth Engine | Yearly land-cover shares for the Vadodara box | Built-up vs tree vs crop trend | City-box scale only |
| **Sentinel-2 NDVI** | ESA Copernicus, via Earth Engine | Monthly mean NDVI | Green-cover trend | Monsoon months cloudy; the dry-season mean is used |
| **VIIRS night lights** | NOAA/NASA, via Earth Engine | Monthly radiance | Urban-activity proxy | Monsoon dips are cloud, not real change |
| **OpenStreetMap** | OSM contributors | 39,647 road segments and 90 industrial polygons | Road density and industry near Bhayli | Volunteer data; completeness varies |
| **ERA5 boundary-layer height** | ECMWF (team pack, city centre) | Hourly mixing height | Ablation tests | Not available for Bhayli's point from the free archive |

### 4.11 Festival calendar
Diwali, Holi, Uttarayan and Navratri dates for 2022–2027, from Government of India / Gujarat public-holiday lists and the Hindu calendar (`data/raw/calendar/festivals.csv`). They are used as target-day features, including a `diwali_window` (Diwali −2 to +3 days).

---

## 5. Datasets tested, considered or rejected, and why

| Dataset / option | Status | Evidence / reason |
|---|---|---|
| **NASA POWER** daily weather | **Replaced by IMD** | It worked (r = 0.95 temperature vs ERA5) but you chose Indian sources. Kept in `_superseded/`. |
| **NASA FIRMS** fires (MODIS + VIIRS S-NPP) | **Replaced by ISRO Bhuvan** | It worked and captured non-forest fires (~170–280 a year within 25 km). Its public 2026 archive needed a MAP_KEY. Replaced at your request; kept in `_superseded/`. Bhuvan is weaker for *local* burning (section 4.5). |
| OpenAQ **API** v3 | Not used | Returns HTTP 401 without a key. The **public S3 archive** gives the same CPCB data without a key, so that was used instead. |
| CPCB CCR portal | Not used directly | Captcha-protected and manual. The data is identical to OpenAQ's mirror, which was cross-checked against the CPCB bulletin. |
| ORNL DAAC MODIS NDVI service | Rejected | Unreachable (timeouts) during collection. Sentinel-2 NDVI from the team pack used instead. |
| ERA5 boundary-layer height for Bhayli (Open-Meteo archive / historical-forecast API) | Not available | All requests returned empty. The team's city-centre BLH was used in ablations. **It added no robust skill** (stage 1: ±1 %; stage 2: better in LOMO, worse in the strict forward test). |
| Archived weather forecasts for leads 8–15 days | Not available | The Previous-Runs API goes only to 7 days. Days 8–15 are evaluated with observed weather (upper bound) and climatological weather (lower bound). |
| Bhuvan **agricultural-fire** layer | Rejected | Lists only the latest individual passes (e.g. 1–2 Nov 2026); returns nothing for Gujarat or for historical dates |
| **IMDAA** reanalysis (NCMRWF, 12 km) | Not usable | Covers 1979–2020 only; our training period is 2022–2026 |
| **NCMRWF "IMDAA-like" NCUM** analyses (2021+) | **Pending** | A genuine Indian alternative to ERA5, but it needs your registration at rds.ncmrwf.gov.in. There is also no open Indian 15-day forecast to match it at run time. Adopt only if it scores no worse than ERA5. |
| SAFAR / IITM early-warning system | Not usable | City-specific (Delhi, Mumbai, Pune, Ahmedabad); no Vadodara coverage or downloadable history found |
| INSAT-3D/3DR aerosol (ISRO MOSDAC) | Rejected | Measures the whole air column, not ground concentrations; registration required. The team found similar satellite AOD (MODIS) correlates only r = 0.31 with ground PM10. |
| Sentinel-5P NO₂/SO₂/CO, MODIS MAIAC AOD, MERRA-2 AOD (team pack) | Not used | Column quantities with gaps; Sentinel-5P SO₂/HCHO are noisy over a small city box; the team found weak links to ground values (S5P NO₂ r = 0.48 with ground NO₂) |
| **Nandesari** CPCB station (team pack) | Not used | Industrial site; gappy (2020–2026); tracks the city loosely (r = 0.48 with Vadodara 2026 AQI) |
| Ahmedabad / Ankleshwar / Gandhinagar bulletins | Not used | Different airsheds; Vadodara has its own station |
| CAMS and ERA5 copies in the team pack | Not used | They are at the city centre (22.307, 73.181). Our own downloads are at Bhayli; the weather matches the team's copy at r ≥ 0.94. |
| WorldPop population, Census | Not a model input | Static (annual/decadal), so it can't explain daily changes. Kept for exposure analysis in the remedy module. |
| Fire features in the model | **Tested and dropped** | Fire ablation: no gain (AQI test 17.47 with vs 17.18 without) |
| RERA activity, vehicle registrations, NDVI as model features | **Tested and dropped** | No gain (within ±2 %); they change over months or years and are invisible to CAMS |

---

## 6. The team's 10 proposed parameters: what happened to each

| # | Proposed parameter | Final treatment | Justification |
|---|---|---|---|
| 1 | Government tenders (VMC) | Remedy-module evidence | No daily time series; no award dates or values; only 10 road tenders |
| 2 | Residential development (GujRERA) | **Tested as a feature (no gain)** → remedy evidence | Changes monthly and is invisible to CAMS. Strong evidence that **Bhayli is Vadodara's #1 construction hotspot**. |
| 3 | Satellite images for deforestation | Tested (NDVI, no gain) → remedy evidence | Green cover changes over years. Dynamic World: trees 13.4 → 17.2 %, built-up 24.6 → 31.6 % (city box). |
| 4 | AQI over past years | **Used**: CAMS history (stage 1) + CPCB ground (stage 2) + NAMP level check | Core of the model |
| 5 | Weather patterns and geology | **Weather used** (strongest driver); geology not used | Geology/terrain is constant for a single site |
| 6 | Population count | Not a model input | Static; useful for exposure in the remedy module |
| 7 | Industrial emissions | Captured indirectly (CAMS emissions inventory); 27 industrial sites within 10 km mapped | Point inventories are static. Ground SO₂ is low (7 µg/m³), so industry is not a primary local driver. |
| 8 | Radius of target area | **Defined:** 25 km / 100 km fire rings; 3/5/10 km neighbourhood | Transport-distance reasoning (section 2) |
| 9 | Waste burning | **Tested as a feature (no gain)**; Bhuvan fires as regional evidence | Bhuvan can't measure local burning (section 4.5) |
| 10 | Vehicle count (RTO) | **Tested as a feature (no gain)** → remedy evidence | Registrations rise steadily (16 % over 2017–2025), with no daily signal. Traffic appears in the CO/NO₂ features and the rush-hour peaks. |

---

## 7. Data preprocessing

### 7.1 CPCB National AQI (NAQI) method: `common/aqi.py`
**Averaging periods (CPCB):**
- PM10, PM2.5, NO₂, SO₂: 24-hour mean.
- CO, O₃: maximum 8-hour running mean.
- CO is in mg/m³; everything else in µg/m³.

**Sub-index:** linear interpolation between breakpoints:
```
I = I_lo + (C − C_lo)(I_hi − I_lo)/(C_hi − C_lo)
AQI = max(sub-indices)
```
The AQI is valid only if at least 3 pollutants are present, including PM10 or PM2.5.

**Categories:** Good 0–50 · Satisfactory 51–100 · Moderate 101–200 · Poor 201–300 · Very Poor 301–400 · Severe 401–500.

The full breakpoint table is in Appendix 18.3. Negative values (only from model outputs) are clipped to 0. An inverse function converts sub-indices back to concentrations, for the live feed.

### 7.2 Completeness rules
| Data | Rule | Result |
|---|---|---|
| CAMS / ERA5 daily values | ≥ 18 of 24 hours (75 %) | 0 invalid days |
| CPCB ground daily values | ≥ 16 hours (CPCB rule) | 288 valid AQI days |
| Bhuvan fires | Days with no detections anywhere in India = **unknown (NaN)**, not 0 | 31 NaN days in 2022–26 (14 not yet published, 17 scattered) |

### 7.3 Weather aggregation (hourly → daily)
| Daily feature | Computation | Physical meaning |
|---|---|---|
| `temp_mean/max/min` | mean / max / min of hourly temperature | Photochemistry, mixing |
| `temp_range` | max − min | **Stability proxy:** large range = clear nights with strong inversions |
| `rh_mean`, `dewpoint_mean` | daily mean | Moisture, monsoon, aerosol growth |
| `precip_sum` | daily sum | Wet deposition (washout) |
| `pressure_mean` | mean | Stagnant high-pressure conditions |
| `cloud_mean`, `radiation_sum` (MJ/m²) | mean, sum | Photochemistry |
| `wind_mean/max`, `gust_max` | mean / max | Ventilation |
| `wind_u`, `wind_v`, `wind_dir` | **vector mean** of u/v components | Transport direction. Averaging angles directly is wrong: the mean of 350° and 10° is 0°, not 180°. |

### 7.4 Fires and calendar
Bhuvan detections are counted per day within 25 km and 100 km, using haversine distances. The festival flags are `is_diwali`, `is_holi`, `is_uttarayan`, `is_navratri` and `diwali_window`.

### 7.5 Output: `data/processed/daily_bhayli.csv`
1,592 rows (2022-08-05 → 2026-12-13), with:
- pollutants and sub-indices;
- AQI, prominent pollutant and category;
- 15 weather columns;
- 2 fire columns;
- 5 festival flags.

0 missing AQI or weather days; 31 missing fire days. See `02_preprocessing/quality_report.json`.

### 7.6 Ground-data processing: `common/ground.py`
- **Units:** OpenAQ labels CPCB gas values "ppb" until 7 Dec 2026 and µg/m³ from 8 Dec. The values are **CPCB native units**. Proof:
  - CO at "2 ppb" is physically impossible (ambient CO is hundreds of ppb).
  - The series doesn't jump across the switch (CO 2.18 → 2.15 mg/m³).

  So "ppb"-labelled values are used as-is, and µg/m³-labelled CO is divided by 1000.
- **Daily averages** use CPCB rules (24-hour mean with ≥ 16 hours; 8-hour maximum for CO and O₃), then AQI via `common/aqi.py`.
- **Live feed:** each snapshot's 24-hour window is assigned to the day of its midpoint (`last_update − 12 h`). AQI = max sub-index (≥ 3 pollutants incl. PM); PM2.5 concentration by inverse sub-index. Archive days take priority over live days.

---

## 8. Exploratory data analysis: every chart explained

The script is `03_eda/eda.py`, which produces 20 charts in `03_eda/figures/` and tables in `03_eda/tables/`. Each chart below is described with **what it shows**, **how the data is spread**, and **why it was made / what it decided**.

### 8.1 Distribution summary of the modelling data (CAMS + ERA5, 1,592 days)
| Variable | Mean | Std | Min | 25 % | Median | 75 % | Max | Shape |
|---|---|---|---|---|---|---|---|---|
| AQI (CAMS) | 132.1 | 47.6 | 28.4 | 91.9 | 134.1 | 163.9 | 313.1 | Near-symmetric (skew 0.34), bimodal by season |
| PM2.5 (µg/m³) | 32.2 | 17.2 | 0.7 | 18.9 | 28.1 | 41.5 | 137.0 | Right-skewed (skew 1.21) |
| PM10 | 48.2 | 21.4 | 1.0 | 32.4 | 44.8 | 60.5 | 139.7 | Right-skewed |
| NO₂ | 20.4 | 12.2 | 0.0 | 11.5 | 16.6 | 26.6 | 78.9 | Right-skewed |
| SO₂ | 11.9 | 4.8 | 0.3 | 8.7 | 11.1 | 14.2 | 38.8 | Moderately skewed |
| O₃ 8-h max | 118.4 | 34.0 | 28.4 | 91.8 | 122.9 | 142.6 | 210.0 | Left-leaning; high Mar–Apr and Oct |
| CO 8-h max (mg/m³) | 0.55 | 0.30 | 0.06 | 0.27 | 0.51 | 0.75 | 1.67 | Mild skew |
| Mean temperature (°C) | 27.8 | 3.8 | 17.6 | 25.6 | 27.6 | 30.1 | 38.0 | Near-normal |
| Temperature range (°C) | 10.7 | 3.8 | 0.7 | 7.0 | 11.5 | 13.6 | 21.4 | Bimodal (monsoon vs dry season) |
| RH (%) | 58.5 | 20.1 | 8.8 | 43.2 | 56.4 | 78.0 | 95.3 | Bimodal |
| Rain (mm/day) | 3.1 | 10.5 | 0 | 0 | 0 | 1.0 | 257.9 | Extremely skewed: ≥ 50 % of days dry |
| Wind (m/s) | 2.66 | 1.01 | 0.73 | 1.96 | 2.44 | 3.15 | 8.45 | Right-skewed; strongest in the monsoon |
| Pressure (hPa) | 1005.1 | 5.1 | 990.7 | 1001.3 | 1005.2 | 1009.5 | 1014.7 | High in winter, low in the monsoon |

**Annual means (CAMS):** AQI 126 (2023) → 135 (2024) → 135 (2025) → 138 (2026). PM10 fell from 51.6 to 43.7 (2023 → 2026).

### 8.2 Chart-by-chart
| # | Chart | What it shows / how the data is spread | Why it was made → decision |
|---|---|---|---|
| 01 | `01_aqi_timeseries.png` | Daily CAMS AQI (uncalibrated) with category bands. A clear annual wave: **Moderate (101–200) Oct–May, Satisfactory (51–100) Jul–Aug**, spikes to ~300 in Feb–Mar. The 30-day mean ranges from ~60 (monsoon) to ~210 (Mar 2025). | See the level, seasonality and extremes → justified seasonal features and a 15-day horizon |
| 02 | `02_pollutant_timeseries.png` | 6 pollutants with 30-day means. PM2.5, NO₂ and CO peak Nov–Jan; **O₃ peaks Mar–Apr and Oct**; SO₂ is flat (8–15); PM10 is flat-ish (30–80). | Showed pollutants peak at *different* times → the AQI's driver matters, prompting the prominent-pollutant analysis |
| 03 | `03_monthly_seasonality.png` | AQI box plots by month: medians ~170 in Mar–Apr, ~72 in Jul–Aug; the widest spread is in May and Sep (transition months). Sub-index lines: **O₃ sub-index 70–177 dominates every month**; PM2.5 sub-index peaks in Jan (88). | Quantify seasonality → day-of-year sin/cos features; flagged the O₃ dominance |
| 04 | `04_prominent_pollutant_and_categories.png` | Prominent pollutant: **O₃ on 1,551 of 1,592 days**, PM2.5 on 39 (winter), PM10 on 2. Categories: Good 20, Satisfactory 456, **Moderate 1,015**, Poor 99, Very Poor 2, Severe 0. | Exposed the CAMS O₃ issue → led to the ground validation and calibration. The class imbalance means macro precision will be low. |
| 05 | `05_year_over_year.png` | Seasonal curves for each year overlaid. The same shape every year; year-to-year shifts of ±30 AQI in the dry season; 2026 has a higher Feb–Mar. | Check that seasonality repeats → climatology is a valid baseline |
| 06 | `06_stl_decomposition.png` | STL on **weekly** means (period 52). The seasonal component carries **≈84 %** of weekly variance; residual ≈23 %; trend rises **+4.2 AQI/year** (≈122 → 139). | Separate trend, season and noise → rolling 30/60-day level features. Redone on weekly data (section 15). |
| 07 | `07_acf_pacf.png` | Autocorrelation decays slowly: r = 0.84 (1 day), 0.74 (2), 0.60 (7), 0.52 (15), 0.41 (30), ~0 (60), 0.57 (365, seasonal). PACF: strong lag 1, small lags 2–5. | Choose the lag features → lags 0–6, 13, 20, 27 and rolling means |
| 08 | `08_correlation_heatmap.png` | Spearman correlations. With AQI: O₃ 0.99 (by construction), temperature range +0.69, CO +0.68, RH −0.68, rain −0.65, wind −0.61, cloud −0.59, fires_100km +0.45 (seasonal coincidence). Strong collinearity among RH/dew point/rain/cloud (0.67–0.89). | Rank the drivers → target-day weather features. Collinearity is why tree models were preferred. |
| 09 | `09_weather_vs_aqi.png` | Scatter of 8 weather variables vs AQI, coloured by month. AQI rises steadily with temperature range (5 → 15 °C: AQI ~70 → ~170); falls with wind (> 4 m/s rarely above 100) and with RH above 70 %; any rain (symlog axis) cuts AQI. Non-linear, season-dependent clusters. | Show the shape of the relationships → non-linear models (GBMs) |
| 10 | `10_wind_direction.png` | Wind roses. **SW is the most frequent (544 days, monsoon) and cleanest (PM2.5 20)**; N (44.2), E (44.2), NE (42.8) and NW (36.9) bring polluted land air; S 26.7. | Direction matters, not just speed → u/v wind components as features |
| 11 | `11_fires.png` | Map: Bhuvan points cluster 50–100 km E/SE (forested hills); almost none near Bhayli. Monthly fires within 100 km: **Mar ~382, Apr ~269, May ~158**, Jul–Aug ~0, while PM2.5 peaks Nov–Jan. | Test burning as a driver → fires peak when PM2.5 is falling, so they're secondary; confirmed by the ablation (no gain) |
| 12 | `12_diwali_effect.png` | PM2.5 from −10 to +10 days around Diwali. CAMS by year: +10.8 % on days 0 to +2 vs the week before, noisy. **CPCB ground 2026: about doubles (+95 %)**, with the highest values (80–94 µg/m³) 5–9 days after Diwali. | Quantify the festival effect → `diwali_window` feature. Revealed that CAMS underplays local festival emissions. |
| 13 | `13_day_of_week.png` | Weekday deviation: AQI ±2 %; NO₂ +3.9 % (Tue), −3.6 % (Sun); CO ±2 %. | Test a traffic weekday cycle → weak; the weekday feature is kept but carries little |
| 14 | `14_predictability_horizon.png` | Persistence r falls from 0.84 (1 day) to 0.41 (30 days). Leave-one-year-out climatology r = **0.73**, so **persistence beats climatology only up to 2 days**. | Decide the forecast design → beyond 2 days, weather and season must carry the forecast; justifies the direct multi-horizon model with target-day weather |
| 15 | `15_era5_vs_imd.png` | Scatter, ERA5 vs IMD: Tmax r 0.95, bias +0.06 °C; Tmin r 0.97, bias +1.06 °C; rain r 0.74, bias +0.72 mm/day, 91 % rain-day agreement. | Validate the model's weather against the official Indian source → ERA5 trusted |
| 16 | `16_bhuvan_fire_data_quality.png` | India-wide detections peak every Mar–Apr (up to ~6,000/day in 2021). Distance from Bhayli: median ~80 km every year; **no detections within ~21 km before 2025**. Yearly counts within 100 km: 781, 625, 1,223, 479, 615, 552, 1,118, 1,573; within 25 km: 0–1 until 2024, then 22 and 68. | Establish what Bhuvan can and can't show → it can't measure local burning; trends not interpretable |
| 17 | `17_imd_vs_era5_seasonal.png` | Monthly rain: ERA5 wetter in Jul (332 vs 267 mm), Aug (227 vs 153) and Sep (227 vs 169). Tmax: ERA5 ~1 °C hotter in Apr–May, ~1 °C cooler in Sep–Oct. Tmin: ERA5 +1.6 to +2.0 °C in Dec–Feb. Yearly Tmin bias +0.3 → +1.7 °C. | Characterise ERA5's biases by season → systematic, absorbed by the models; IMD grid-resolution caveat |
| 18 | `18_aqi_by_imd_rain_class.png` | Median CAMS AQI: no rain **146** (1,202 days), very light 90, light 77, moderate 73. Ground (2026): 100 / 88 / 80 / 86; ground PM2.5 45 → 24–28. No "heavy" days at this grid point. | Confirm washout with official rain data → target-day rain is a key input. Ground AQI falls less, because CO isn't washed out. |
| 19 | `19_ground_aqi_overview.png` | Ground AQI 2026 is mostly 80–120, with spikes up to 329 (Feb), 209 (Oct), 213 (Nov). CAMS runs 30–80 higher in the dry season. Monthly ground means: Feb 154, Aug 79 (lowest), Nov 131. Prominent: **CO 159, PM10 78, PM2.5 51, O₃ 0**. Same days: ground mostly **Satisfactory (165)**, CAMS mostly **Moderate (169)**. | Profile the ground truth → the stage-1 output needs calibration. Spikes are the hardest part. |
| 20 | `20_ground_aqi_vs_weather.png` | Same 288 days, Spearman. Ground AQI: temperature range +0.64, RH −0.59, wind −0.58, rain −0.52, pressure +0.45. Ground PM2.5 is stronger (RH −0.72, temperature range +0.73). CAMS is strongest (RH −0.74, wind −0.71). | Check that the ground responds to the same drivers → the design (weather-driven stage 1 + calibration) is sound; the CO floor dampens ground sensitivity |

### 8.3 Additional analysis charts in other phases
| Phase | Charts | Purpose |
|---|---|---|
| 05 | metric vs horizon, forecast vs actual (h = 1/7/15), confusion matrices, feature importance, realistic vs observed weather | Stage-1 evaluation (section 10) |
| 07 | ground vs CPCB bulletin; unit-switch continuity; CAMS vs ground scatter (6 pollutants + AQI); AQI time series; monthly means; NAMP level check | Ground-truth validation (section 11) |
| 08 | calibrated vs actual (h = 1/7/15); MAE vs horizon; category confusion raw vs calibrated (latency 0 and 4) | Stage-2 evaluation (section 12) |
| 09 | construction by area; active construction (Bhayli vs city); ground diurnal and PM ratio; vehicles; roads/industry map; land cover/NDVI/night lights; Bhuvan fires; VMC tenders | Remedy evidence (section 13) |

---

## 9. Feature engineering

**Set-up: the direct multi-horizon strategy.** A forecast is issued at the end of day *t* and predicts day *t+h*, with a **separate model for each h = 1…15**:
- **Why direct:** a recursive model feeds its own predictions back in, so errors compound. Separate models avoid that.
- **Each horizon learns its own weighting:** history dominates at h = 1; season and weather dominate at h = 15.

| Group | Count | Known when | Examples |
|---|---|---|---|
| A. Target history | 21 | at t | `y_lag0…6`, `y_lag13/20/27`, rolling means 3/7/14/30/60, `y_std7/30`, `y_ewm7`, `y_diff1/7`, `y_lastyear_mean15` |
| A. Other pollutants | 16 | at t | lag 0 and 7-day mean of PM10, NO₂, SO₂, O₃, CO, dust, AOD (+ PM2.5 or AQI) |
| A. Recent weather | 29 | at t | lag 0 and 7-day mean of 14 weather variables + 30-day rain |
| B. Target-day calendar | 12 | always | day-of-year sin/cos (annual and semi-annual), month, weekday, weekend, 5 festival flags |
| C. Target-day weather | 11 | from the weather forecast | temperature, temperature range, RH, dew point, rain, pressure, cloud, wind, u, v, radiation |
| Horizon index | 1 | – | `horizon` |
| **Total in the deployed models** | **90** | | |
| D. Fires (ablation only) | 4 | at t | `fires_25km_lag0/sum7`, `fires_100km_lag0/sum7` |

**Leakage guards:**
- Lags and rolling windows only look back from day t.
- `y_lastyear_mean15` uses days t−372 to t−358.
- Climatology and fallback weather use training data only.
- Data is split on the **target date**.
- Group C uses **perfect prognosis**: trained on observed weather, run on forecast weather, and re-tested with real forecasts.

**Strongest correlations with AQI(t+h)**, Spearman, h = 1 → 15:
- `y_lag0`: 0.87 → 0.55.
- `y_ewm7`: 0.82 → 0.58.
- `t_wx_temp_range`: 0.69 → 0.69.
- `t_wx_rh_mean`: −0.68 → −0.67.
- `t_wx_precip_sum`: −0.65.
- `t_wx_wind_mean`: −0.61.

History fades with horizon; target-day weather doesn't.

---

## 10. Stage 1: the forecasting model

### 10.1 Evaluation design
| Set | Target dates | Use |
|---|---|---|
| Train | 2022-10 → 2025-06-30 (~1,000 days after a 60-day warm-up) | Fitting |
| Validation | 2025-07-01 → 2025-12-31 (184 days) | Tuning, model selection, ablations |
| **Test** | **2026-01-01 → 2026-12-13** (~330–347 days) | **Used once**, after refitting on train + validation; covers a full seasonal cycle |

**Metrics:**
- **Regression:** MAE, RMSE, R², MAPE, bias.
- **CPCB category:** accuracy, macro and weighted precision/recall/F1, and "within ±1 category".

### 10.2 Models compared
| Model | Why included |
|---|---|
| Persistence ("tomorrow = today") | Minimum bar |
| Climatology (±15-day day-of-year mean, training years) | Strong long-range baseline |
| Ridge regression | Linear, interpretable reference |
| Random Forest | Robust non-linear ensemble |
| XGBoost | Gradient boosting |
| **LightGBM** | Gradient boosting; fast; handles missing values |

Two feature sets were tried: **AR + calendar** (no weather) and **AR + calendar + weather**.

### 10.3 LightGBM tuning
A 24-point grid:
- `num_leaves` {7, 15, 31};
- learning rate / trees {0.03 / 500, 0.01 / 1200};
- `min_child_samples` {10, 30}.

Scored on validation MAE at h = 1, 7 and 15. Selected:
- **AQI:** 31 leaves, lr 0.01, 1,200 trees, min_child 30 (validation MAE 12.49).
- **PM2.5:** 15 leaves, lr 0.01, 1,200 trees, min_child 10 (8.20).

Other settings: subsample 0.8, colsample 0.7, L2 regularisation 1.0, seed 42.

### 10.4 Results on the 2026 test set (mean over h = 1–15, observed weather)
| Model | Features | MAE | RMSE | R² | MAPE | Category accuracy | Macro precision | Weighted precision | Within ±1 |
|---|---|---|---|---|---|---|---|---|---|
| Persistence | – | 30.6 | 43.1 | 0.24 | 22.1 % | 73.6 % | 0.35 | 0.74 | 98.6 % |
| Climatology | – | 24.2 | 34.2 | 0.53 | 17.0 % | 84.1 % | 0.34 | 0.77 | 99.4 % |
| Random Forest | no weather | 23.6 | 33.7 | 0.54 | 16.9 % | 83.7 % | 0.36 | 0.78 | 99.4 % |
| Ridge | + weather | 19.5 | 27.9 | 0.68 | 14.4 % | 81.1 % | 0.45 | 0.80 | 99.4 % |
| Random Forest | + weather | 17.8 | 26.7 | 0.71 | 12.8 % | 84.0 % | 0.43 | 0.81 | 99.4 % |
| XGBoost | + weather | 17.2 | 25.5 | 0.74 | 12.4 % | 83.5 % | 0.41 | 0.81 | 99.4 % |
| **LightGBM (selected)** | **+ weather** | **17.2** | **25.6** | **0.74** | **12.2 %** | **83.7 %** | **0.41** | **0.81** | **99.4 %** |

**PM2.5 (µg/m³):**
- Persistence MAE 11.7 (R² 0.05).
- Climatology 9.1 (0.42).
- **LightGBM 8.1 (0.53)**.

**By horizon (LightGBM, AQI):**

| h | 1 | 2 | 3 | 5 | 7 | 10 | 15 |
|---|---|---|---|---|---|---|---|
| MAE | 14.9 | 17.2 | 17.6 | 17.2 | 17.4 | 17.1 | 17.8 |
| R² | 0.79 | 0.74 | 0.73 | 0.73 | 0.73 | 0.74 | 0.71 |

**Selection reasoning:**
- LightGBM had the lowest mean validation MAE; XGBoost was within 0.5.
- Without weather, the models barely beat climatology, which confirms chart 14: target-day weather is essential beyond 2 days.

### 10.5 Realistic test with real weather forecasts (AQI MAE, 2026)
| h | Observed weather (upper bound) | **Real forecast (archived NWP)** | Climatological weather (lower bound) | Climatology baseline | Persistence |
|---|---|---|---|---|---|
| 1 | 14.9 | **15.5** | 18.4 | 24.3 | 18.6 |
| 3 | 17.6 | **19.2** | 23.0 | 24.2 | 28.4 |
| 5 | 17.2 | **19.7** | 23.0 | 24.1 | – |
| 7 | 17.4 | **21.1** | 23.7 | 24.1 | 32.6 |
| 8–15 | 17.1–17.8 | (no archive) | 23.1–23.9 | 24.1 | 31.7–33.9 |

**Reading:**
- **Days 1–7:** the model beats both baselines with real forecasts.
- **Days 8–15:** these sit between the bounds, close to climatology. They are **seasonal guidance**, because weather itself can't be forecast skilfully beyond ~7–10 days.

**PM2.5 with real forecasts:** 6.1 (day 1), 8.2 (day 2), ≈9.1 (days 4–7). That is useful skill to about 3 days.

### 10.6 Feature importance (LightGBM, AQI)
**Top features:**
- target-day mean wind (4–5 % of splits);
- today's AQI (3.7 % at h = 1, falling to 0.8 % at h = 15);
- target-day u/v wind;
- target-day temperature range;
- today's O₃;
- recent AQI changes.

As the horizon grows, importance shifts from history to target-day weather.

### 10.7 Ablations
| Test | Result |
|---|---|
| Fire features (ISRO Bhuvan), validation / test | AQI 13.04 → 13.01 / **17.18 → 17.47**; PM2.5 9.23 → 9.26 / 8.11 → 8.09. **No gain; dropped.** |
| Boundary-layer height (team ERA5), mean h = 1/3/7/15 | AQI test 16.91 → 16.99; PM2.5 7.63 → 7.59. **No meaningful gain.** |
| Slow drivers (RERA, Vahan, NDVI; lagged one month) | AQI 16.91 → 17.01; PM2.5 7.63 → 7.56. **No meaningful gain.** |

### 10.8 Category metrics: interpretation
- **Accuracy ≈ 84 % is matched by climatology**, because most days are "Moderate", so accuracy alone is weak evidence.
- **Macro precision ≈ 0.41**, because the rare classes (Good: 20 days; Very Poor: 2) are almost never predicted.
- **Regression pulls extremes toward the mean**, so spikes are under-forecast.
- **"Within ±1 category" is 99.4 %.**
- **80 % intervals** = the 10th–90th percentile of validation residuals for each horizon.

---

## 11. Ground-truth validation

### 11.1 CAMS vs CPCB ground (2026, ~288 days)
| Variable | Ground mean | CAMS mean | Ground ÷ CAMS | r |
|---|---|---|---|---|
| PM2.5 | 44.8 | 29.4 | **1.52** | **0.77** |
| PM10 | 88.4 | 41.9 | **2.11** | 0.57 |
| NO₂ | 11.2 | 17.9 | 0.63 | 0.41 |
| SO₂ | 7.2 | 11.1 | 0.65 | 0.16 |
| CO 8-h (mg/m³) | 1.98 | 0.47 | **4.24** | 0.40 |
| O₃ 8-h | 6.5 | 121.3 | 0.05 | 0.59 |
| **AQI** | **105.8** | **136.5** | 0.78 | 0.59 |

**Prominent pollutant (days):**

| | CO | PM10 | PM2.5 | O₃ |
|---|---|---|---|---|
| Ground | 159 | 78 | 51 | 0 |
| CPCB bulletin | 124 | 89 | 52 | 0 |
| CAMS | 0 | 1 | 7 | 339 |

**Monthly 2026 (ground vs CAMS AQI):**

| Month | Ground | CAMS |
|---|---|---|
| Feb | 154 | 176 |
| Apr | 112 | 175 |
| Jul | 95 | 78 |
| Oct | 111 | 186 |
| Nov | 131 | 163 |

### 11.2 Conclusions
1. **CAMS gets the timing of PM2.5 episodes right** (r = 0.77) but **the level wrong**. It misses dust (PM10 is half of ground) and local combustion (CO is a quarter).
2. **CAMS AQI is too high for the wrong reason (O₃)**, by about 30–80 points in the dry season.
3. **NAMP 2017–21** (PM10 126 µg/m³) confirms the PM10 gap is long-standing.
4. Therefore stage 1 is kept for its *dynamics*, and **stage 2 calibrates the level** to CPCB.

---

## 12. Stage 2: calibration to CPCB ground AQI

### 12.1 Design
- **Inputs:**
  - the stage-1 forecast for day t+h (genuinely out-of-sample for 2026);
  - the CPCB ground AQI at the origin;
  - the 7-day ground mean;
  - for the PM2.5 model, ground PM2.5.
- **Ground delay:** the inputs respect the real data delay: **0 days with the live feed, 4 days with the archive.** Each model is trained with exactly the delay it will face.
- **Pooling:** rows from all 15 horizons are pooled (~4,300 rows).
- **Validation:**
  - **LOMO:** leave-one-month-out.
  - **FWD:** strict forward-chaining. Train only on earlier months, predict May–Dec.
  - **Realistic re-test:** rebuilt with real archived weather forecasts.
- **Selection rule:** the lowest **average MAE of LOMO and FWD**, so the model must work in both.

### 12.2 Candidates (ground AQI, latency 4 d)
| Model | LOMO MAE | FWD MAE | Average | LOMO category accuracy |
|---|---|---|---|---|
| Raw stage-1 (uncalibrated) | 40.6 | 30.9 | 35.7 | 63.1 % |
| Ground persistence (t−4) | 24.9 | 18.5 | 21.7 | 62.1 % |
| Linear bias correction | 20.0 | 17.9 | 19.0 | 71.6 % |
| Ridge-MOS, 18 features | 19.3 | 26.6 | 23.0 | 72.7 % |
| LightGBM-MOS, 18 features | 20.0 | 23.0 | 21.5 | 72.2 % |
| Ridge-MOS without ground data | 21.4 | 41.4 | 31.4 | 68.1 % |
| **Compact Ridge (stage-1 + recent ground), selected** | **18.0** | **15.7** | **16.9** | **73.5 %** |

**Why compact wins:**
- The 18-feature models fit the LOMO folds but **fail the forward test**. Trained on Feb–Apr, they have never seen a monsoon.
- The 3-input model is robust in both tests.

The compact model was added after the first comparison. That is one extra candidate judged on the same CV, so its margin over linear correction (16.9 vs 19.0) should be read with caution.

**Model (AQI, standardised Ridge coefficients):**
```
ground AQI ≈ 105.8 + 13.2·z(stage-1 AQI) + 5.1·z(7-day ground mean) − 1.3·z(ground AQI at lag)
```

**Ground PM2.5:**
- Compact model averaged 10.4 µg/m³ (LOMO 10.9, FWD 9.9).
- Linear correction 11.0; raw 15.0.

### 12.3 Live feed (latency 0 d) vs archive (latency 4 d)
| Ground AQI MAE, real forecasts | Day 1 | Day 2 | Day 3 | Day 5 | Day 7 | Selection average |
|---|---|---|---|---|---|---|
| Archive (4 d) | 17.87 | 18.51 | 18.70 | 18.31 | 18.17 | 16.88 |
| **Live (0 d)** | **17.08** | **17.78** | **17.92** | **17.87** | 18.34 | **16.64** |
| Uncalibrated | 40.96 | 42.38 | 43.29 | 43.03 | 42.29 | – |

**Ground PM2.5, real forecasts:**
- Archive: 9.83 / 10.88 / 11.20 (days 1 / 3 / 7).
- **Live: 9.52 / 10.67 / 11.00.**

**Reading:**
- **The live feed helps on days 1–5** (0.4–0.8 AQI points better).
- **From day 7 on, the two are equal within noise.**

**Deployment rule:**
- **Live model:** used when a live CPCB value exists for the origin day or the day after.
- **Archive model:** used otherwise.
- **Linear-correction fallback:** used if no ground data in the window t−10…t−4.

### 12.4 Accuracy profile (live model)
- **Ground AQI:** MAE ≈ 17–18 at every horizon; R² ≈ 0.2–0.27; category ≈ 73–75 %.
- **Ground PM2.5:** R² ≈ 0.42–0.57.

The low R² for AQI arises because the ground AQI is **flat** (80–120, held up by CO) with **short spikes** that aren't predicted.

---

## 13. Drivers and hotspots (evidence for the remedy module)

### 13.1 Construction: Bhayli is Vadodara's #1 hotspot
| Evidence | Value |
|---|---|
| Your GujRERA file (770 projects) | **Bhayli #1 by area: 60 projects (7.8 %)** (28 residential, 25 mixed, 7 commercial), ahead of Kapurai (35) and Bil (32) |
| Team GujRERA (2,956 projects) | **PIN 391410 #1 of all PINs (211 projects)** |
| Active projects in Bhayli | 73 (Jan 2017) → ~120 (2019) → 51 (late 2023) → **87 (Dec 2026)**, rising since 2024 while the city total falls. Bhayli has 7.3 % of the city's active projects. |

### 13.2 Ground pollutant signature (CPCB Bapunagar)
| Evidence | Value | Meaning |
|---|---|---|
| PM10/PM2.5 ratio | median **2.09**; > 2 in Apr–Sep | Coarse dust: construction, roads, soil |
| PM10 > 100 µg/m³ (NAAQS 24-hour limit) | **84 of 288 days**, in Feb–May (54) and Oct–Nov (23), none in Jun–Aug | Dust exceedances in the dry months |
| PM2.5 > 60 µg/m³ (NAAQS) | **60 of 288 days**, Oct–Apr, peaking in Nov (14) and Feb (12) | Winter–spring stagnation |
| Daily cycle | Peaks at **7–9 am** and, most strongly, **8–10 pm** (PM10 and NO₂ highest at 21:00) | Traffic + the shallow night-time mixing layer |
| Prominent pollutant | CO 159, PM10 78, PM2.5 51 | Combustion + dust |

### 13.3 Traffic (Vahan, RTO GJ6)
- **New registrations:** 125,566 (2017) → **146,024 (2025)**, up 16 %. There was a dip in 2020–21 (COVID).
- **EV share:** 0.1 % (2019) → 4.6 % (2022) → 5.3 % (2025) → **8.8 % (2026, Jan–Sep)**.
- **Diesel share:** 11.1 % → 9.4 %.

### 13.4 Roads and industry (OpenStreetMap)
- **Road density within 3 km of Bhayli:** **17.2 km/km²**, against 7.6 for the city box. Major roads: 1.28 vs 0.89.
- **Industry:** 3 industrial polygons within 5 km (nearest 3.7 km) and **27 within 10 km**, including GSFC at 9.2 km.

### 13.5 Land cover (Vadodara box)
| Measure | 2017 | 2026 |
|---|---|---|
| Built-up | 24.6 % | **31.6 %** |
| Trees | 13.4 % | 17.2 % |
| Cropland | 56.3 % | 45.9 % |
| Dry-season NDVI | 0.414 | 0.424 (flat) |
| Night lights (to 2025) | 6.9 | **11.1** (+60 %) |

### 13.6 Burning (ISRO Bhuvan)
- **Regional season:** fires within 100 km peak in **Mar–May**.
- **Local burning:** can't be measured near Bhayli (section 4.5).

### 13.7 VMC tenders
347 awarded tenders:
- **By type:** water 181, drainage 75, road 10.
- **By zone:** East 71, North 49, West 46, South 11, unknown 170.
- **Bhayli:** mentioned 6 times.

### 13.8 Summary for the remedy module
| Source | Evidence strength | When | Candidate remedies |
|---|---|---|---|
| Construction dust | **Strong** | Feb–May, Oct–Nov | Dust barriers and covering, sprinkling, wheel-wash, enforcing construction dust rules |
| Road dust and traffic | **Strong** | 7–9 am, 8–10 pm, winter | Mechanical sweeping, paved shoulders, signal timing, public transport, EV uptake |
| Winter stagnation | **Strong** | Oct–Apr nights | Forecast-triggered measures, e.g. restrict construction on forecast "Poor" days |
| Open / waste burning | Medium, local level unknown | Mar–May (regional) | Waste-collection coverage, enforcement; field data needed |
| Industry | Moderate (SO₂ low) | Year round | Not a primary local driver |
| Green cover | City trees stable; local loss unknown | – | Green buffers on major roads and around construction sites |

---

## 14. The live 15-day forecast

### 14.1 How a forecast is issued (`06_forecast/forecast_next_15_days.py --refresh`)
1. Refresh CAMS, ERA5, the CPCB archive and a CPCB live snapshot; rebuild the daily table.
2. Download the 16-day weather forecast and aggregate it with the training function; any uncovered day falls back to climatology.
3. Stage 1: run the 15 LightGBM models for AQI and PM2.5.
4. Stage 2: choose the live, archive or fallback calibration; apply it; add 80 % intervals.
5. Also fetch CAMS's own 4–5-day chemical forecast, for reference only.
6. Save `outputs/latest_forecast.csv`, `forecast_<origin>.csv` and `.png`.

### 14.2 Output columns
| Column | Meaning |
|---|---|
| `aqi_forecast`, `aqi_low80`, `aqi_high80`, `aqi_category` | Headline: ground-calibrated AQI and range |
| `pm2_5_forecast`, `pm2_5_low80`, `pm2_5_high80`, `pm2_5_category` | Ground-calibrated PM2.5 |
| `confidence` | Validated (≤ 7 days) or seasonal guidance (> 7) |
| `calibration` | Latency 0 / 4 / fallback, and the latest CPCB date and source |
| `s1_*` | Stage-1 CAMS-scale values (diagnostic) |
| `wx_*` | Weather used for the target day |
| `cams_own_forecast_aqi_uncalibrated` | CAMS chemical forecast (diagnostic) |

### 14.3 Current forecast (issued 13 Dec, run 15 Dec 2026; live calibration with the CPCB value of 14 Dec, AQI 96)
| Dates | Calibrated AQI | 80 % range | Category | PM2.5 (µg/m³) |
|---|---|---|---|---|
| 14 Dec | 107 | 87–129 | Moderate | 52 |
| 15 Dec | 111 | 91–137 | Moderate | 52 |
| 16 Dec | 116 | 94–139 | Moderate | 59 |
| 17–20 Dec | 111–114 | ~87–138 | Moderate | 48–57 |
| 21–28 Dec | 105–117 | ~82–142 | Moderate | 62–82 (seasonal guidance) |

### 14.4 Operating it
- **Run daily:** `--refresh` at ~09:00 IST (Windows Task Scheduler). Running daily also builds up the CPCB live-snapshot log.
- **Retrain stage 2 monthly:** `train_calibration.py --latency 4` and then `--latency 0`.
- **Retrain stage 1 every few months.**
- **API key:** set your own `DATA_GOV_IN_API_KEY` for reliable live data.

---

## 15. Quality assurance: checks run, bugs found and fixed

### 15.1 Verification checks
| Check | Result |
|---|---|
| Recomputed ground AQI vs CPCB bulletin | r = 0.936, MAE 6.8, 86 % same category |
| Our OpenAQ download vs the team's file | Identical 6,960 hours; AQI within 0.9 |
| Unit-label switch continuity | No jump; physically consistent |
| ERA5 vs IMD / NASA POWER / team ERA5 | r 0.74–0.97 |
| Reproducibility: full pipeline rerun | Identical metrics |
| **Source swap (NASA → IMD / Bhuvan)** | **Deployed models identical:** every test and validation metric unchanged; predictions differ < 10⁻¹³; both calibration models identical |
| Live-feed failure test | The script exits normally; the forecast falls back to the archive model |

### 15.2 Bugs and errors found and fixed during the project
| Issue | Fix |
|---|---|
| Unicode error writing metadata (µ) on Windows | UTF-8 file encoding |
| Duplicate index when concatenating fire files | `ignore_index=True` |
| Ridge predicted negative PM2.5, so categories failed | Predictions clipped at 0; the sub-index handles negatives |
| An all-NA row broke the prominent-pollutant computation | NA-safe `idxmax` |
| **Vahan fuel classes renamed in 2024** (the EV share first read as 0.2 %) | Keyword grouping (real share 8.8 %) |
| Area ranking counted "unknown" as an area | Excluded missing areas |
| Claim "PM2.5 > 60 mostly Nov–Feb" was inaccurate | Corrected to Oct–Apr (peaks Nov, Feb) |
| Docs said 96 features | Corrected to 90 (96 counted ablation-only fire features) |
| **IMD rainfall day misaligned** (r = 0.51) | Correct convention: 24 h ending 08:30 IST (r = 0.74) |
| Bhuvan downloader stalled (in-order result blocking; hung requests) | Results written as they complete; (connect, read) timeouts; parallel requests |
| Recent Bhuvan days marked done while unpublished | Empty days within the last 45 days re-checked each run |
| Live-feed failure would have stopped the daily run | Non-fatal handling + automatic fallback |
| **STL on daily data was unreliable** (season absorbed noise) | Redone on weekly means (period 52, seasonal 13) |
| **Climatology line in chart 14 was leaky** (r = 0.81) | Leave-one-year-out (r = 0.73); conclusion changed from "persistence better for ~7 days" to "~2 days" |
| Chart readability (legends, colour bar, empty class, 2-day January box, misleading fire panel) | All fixed |

---

## 16. Limitations and gaps

### 16.1 Data limitations
| Gap | Impact | What would fix it |
|---|---|---|
| **No monitor at Bhayli.** Ground truth is Bapunagar, 9.8 km away. | The forecast represents city-level CPCB AQI, not Bhayli's street level | A low-cost PM2.5 sensor at Bhayli (the IoT part of KHJ230); stage 2 accepts it directly |
| **Only ~10 months of ground data** (Jan 30 – Dec 10 2026), one station | Calibration uncertainty; Feb and Nov–Dec seen only once | Monthly retraining; more CPCB/GPCB/VMC stations if installed |
| **CAMS stage-1 signal is biased** (O₃, PM10, CO) | Needs calibration; the stage-1 AQI must never be published as the official AQI | Already handled by stage 2; a longer ground record would allow a ground-trained model |
| CAMS history only from Aug 2022 (4.4 years) | Few Diwalis and monsoons; rare extremes poorly learned | Time; or an alternative long history (none open for Vadodara) |
| **Ground O₃ readings faulty** (~6.5 µg/m³) | Can't validate O₃; no effect on the AQI | Ask CPCB/GPCB about the analyser |
| **Bhuvan is a forest-fire product** | Local crop/waste burning near Bhayli unmeasurable; trends not interpretable | Field survey; municipal complaint data; or the NASA FIRMS archive (`_superseded/`) for reference |
| Bhuvan per-date archive lags (ended 29 Nov 2026) | Recent fire days unknown | Re-checked automatically each run |
| IMD temperature grid coarse (1° to 2025) | Weaker temperature cross-check | IMD station data (Data Supply Portal, registration/fee) |
| CPCB live feed has no history (2 snapshots so far) | The latency-0 model relies on daily logging | Run the forecast daily; own data.gov.in API key |
| No boundary-layer height for Bhayli; no archived forecasts beyond 7 days | Days 8–15 can't be validated with real forecasts | – |
| VMC tenders lack dates and values; few road tenders | Can't be quantified | Other VMC / R&B portals |
| NAMP values copied from tables | Citation risk | Spot-check against CPCB publications |

### 16.2 Model limitations
| Gap | Impact |
|---|---|
| **Spikes are under-predicted** (e.g. AQI 200–330 in Feb, Oct, Nov 2026) | The largest remaining error; ground-AQI R² only ≈ 0.2 |
| Days 8–15 rely on weather forecasts with little skill | Seasonal guidance, not precise daily predictions |
| Rare categories (Good, Very Poor) almost never predicted | Macro precision ≈ 0.38–0.41 |
| The compact calibration was chosen after seeing CV results | Small selection bias; re-verify as data grows |
| Snapshot windows ≠ calendar days (live feed) | Up to ~12 h offset; to be measured once the logs overlap the archive |
| Stage 1 trained only to 2025-12-31 | Should be retrained periodically |
| Diwali ground effect from a single year | Indicative only |

### 16.3 Scope not yet covered
| Gap | Status |
|---|---|
| **Environmental Remedy Recommendation Module** | Next step; inputs ready |
| NCMRWF NCUM weather test (Indian ERA5 alternative) | Needs your registration |
| IoT hyper-local monitoring | Future |
| Spatial (multi-point) forecasting across Vadodara | Not attempted; single point |

---

## 17. Next steps
| # | Action | Owner / needs |
|---|---|---|
| 1 | Build the **Environmental Remedy Recommendation Module** (forecast + source evidence → ranked measures) | Ready to start |
| 2 | Register for a data.gov.in API key and set `DATA_GOV_IN_API_KEY` | You |
| 3 | Schedule the daily `--refresh` run (builds the live-feed history) | You / Task Scheduler |
| 4 | Retrain the calibration monthly (`--latency 4`, then `--latency 0`) | Routine |
| 5 | Register at rds.ncmrwf.gov.in for the NCUM test | You |
| 6 | Local burning evidence for Bhayli (field survey / complaints) | Team |
| 7 | Deploy a PM2.5 sensor at Bhayli (IoT) | Team |

---

## 18. Appendices

### 18.1 Glossary
| Term | Meaning |
|---|---|
| AQI / NAQI | India's National Air Quality Index (CPCB, 2014) |
| CAMS | Copernicus Atmosphere Monitoring Service (EU / ECMWF) |
| ERA5 | ECMWF's global weather reanalysis |
| NWP | Numerical weather prediction (weather forecast models) |
| MOS | Model Output Statistics: statistical correction of model output against observations |
| LOMO / FWD | Leave-one-month-out / forward-chaining cross-validation |
| Latency | How old the newest ground data is when a forecast is issued |
| Perfect prognosis | Train on observed weather, run on forecast weather |
| MAE / RMSE / R² | Mean absolute error / root-mean-square error / explained variance |
| Macro precision | Precision averaged equally over categories (penalises missing rare classes) |
| STL | Seasonal-trend decomposition using LOESS |

### 18.2 Metric definitions
- **MAE** = mean of |actual − forecast|, in AQI points or µg/m³. **RMSE** penalises large errors more.
- **R²** = 1 − SSE / total variance. Values below 0 mean worse than predicting the mean.
- **Category accuracy** = share of days where the forecast CPCB category equals the actual.
- **Weighted precision** = precision weighted by category frequency.
- **Within ±1** = forecast category at most one step from the actual.

### 18.3 CPCB AQI breakpoints (concentration ranges)
| AQI | PM10 | PM2.5 | NO₂ | SO₂ | O₃ (8 h) | CO (8 h, mg/m³) |
|---|---|---|---|---|---|---|
| 0–50 | 0–50 | 0–30 | 0–40 | 0–40 | 0–50 | 0–1.0 |
| 51–100 | 51–100 | 31–60 | 41–80 | 41–80 | 51–100 | 1.1–2.0 |
| 101–200 | 101–250 | 61–90 | 81–180 | 81–380 | 101–168 | 2.1–10 |
| 201–300 | 251–350 | 91–120 | 181–280 | 381–800 | 169–208 | 10.1–17 |
| 301–400 | 351–430 | 121–250 | 281–400 | 801–1600 | 209–748 | 17.1–34 |
| 401–500 | > 430 | > 250 | > 400 | > 1600 | > 748 | > 34 |

### 18.4 Where to find each result
| Result | File |
|---|---|
| Daily modelling table | `data/processed/daily_bhayli.csv` |
| Ground daily AQI | `data/processed/ground_bapunagar_daily.csv` |
| EDA findings | `03_eda/tables/key_findings.json` |
| Feature catalog | `04_feature_engineering/output/feature_catalog.csv` |
| Stage-1 test metrics | `05_modeling/results/test_summary.csv`, `test_metrics_by_horizon.csv` |
| Real-forecast test | `05_modeling/results/realistic_weather_eval.csv` |
| Fire ablation | `05_modeling/results/fire_ablation.csv` |
| CAMS vs ground | `07_ground_truth_validation/tables/cams_vs_ground_2026.csv` |
| Calibration results | `08_calibrated_forecast/results/latency_{0,4}d/` |
| Driver tests | `09_drivers_and_hotspots/tables/driver_feature_tests_summary.csv` |
| Remedy evidence | `09_drivers_and_hotspots/tables/evidence.json` |
| Latest forecast | `06_forecast/outputs/latest_forecast.csv` |
| Models | `05_modeling/models/{aqi,pm2_5}/h1..h15.joblib`, `08_calibrated_forecast/models/mos_*_latency_*d.joblib` |
