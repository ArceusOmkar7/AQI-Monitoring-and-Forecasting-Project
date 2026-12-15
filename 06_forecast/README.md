# Phase 6: Live 15-day forecast (ground-calibrated)

**Goal:** use the trained models to produce the AQI and PM2.5 forecast for Vadodara / Bhayli for the next 15 days, **on the scale CPCB reports**.

```bash
python 06_forecast/forecast_next_15_days.py            # use the data already downloaded
python 06_forecast/forecast_next_15_days.py --refresh  # first download the latest CAMS + ERA5 + CPCB ground data (archive + live feed), recommended daily
```

## How it works
1. **Origin.** The last day with CAMS data in `data/processed/daily_bhayli.csv` (currently 2026-12-13).
2. **Weather forecast.** Downloads the hourly 16-day Open-Meteo forecast (ECMWF/GFS) and aggregates it with the **same function used in training**. Any day not covered falls back to climatology.
3. **Stage 1 (phase 5).** 15 LightGBM models give the CAMS-scale AQI and PM2.5 for each day. They appear as the `s1_*` columns.
4. **Stage 2 (phase 8).** The MOS calibration combines the stage-1 forecast with the latest CPCB Bapunagar ground data. The result is the **ground-scale** AQI and PM2.5, with 80 % intervals from cross-validation residuals. Which calibration model runs depends on how recent the ground data is:

   | Ground data available | Calibration model used |
   |---|---|
   | A **live CPCB snapshot** (data.gov.in) for the origin day or the day after | **0-day-latency model** (most accurate on days 1–5) |
   | Only the OpenAQ archive (about 4 days old) | 4-day-latency model |
   | No ground data in the last ~10 days | Fallback linear correction |

   The `calibration` column records which model was used and the date of the latest CPCB value.
5. **Cross-check.** CAMS's own 4–5-day chemical forecast is also fetched. It is uncalibrated and kept for reference only.

## Output (`outputs/`)
| File | Content |
|---|---|
| `latest_forecast.csv` | The most recent forecast (overwritten each run) |
| `forecast_<origin>.csv` | Archived copy of each run, for later verification |
| `forecast_<origin>.png` | The last 60 days of ground AQI, plus the calibrated forecast and interval and the uncalibrated stage-1 forecast |

**Main columns**

| Column | Meaning |
|---|---|
| `aqi_forecast`, `aqi_low80`, `aqi_high80`, `aqi_category` | **Headline:** ground-calibrated CPCB AQI and its 80 % interval |
| `pm2_5_forecast`, `pm2_5_low80`, `pm2_5_high80`, `pm2_5_category` | Ground-calibrated PM2.5 (µg/m³) and its CPCB sub-index category |
| `confidence` | "validated (NWP lead ≤ 7 d)" or "seasonal guidance (lead > 7 d)" |
| `calibration` | Which MOS model was used (ground latency 0 d / 4 d / fallback), and the date and source of the latest CPCB value |
| `s1_aqi`, `s1_pm2_5` (+ intervals) | Stage-1 CAMS-scale values (diagnostic only) |
| `wx_*` | Forecast weather used for the target day |
| `cams_own_forecast_aqi_uncalibrated` | CAMS's own chemical forecast (diagnostic only) |

## Forecast issued 2026-12-13 (run on 15 Dec; CPCB live feed, latency 0 d; latest CPCB value: 14 Dec, AQI 96)
| Dates | h | Calibrated AQI | 80 % interval | Category | Calibrated PM2.5 | Stage-1 (CAMS scale) |
|---|---|---|---|---|---|---|
| 14 Dec | 1 | 107 | 87–129 | Moderate | 52 | 132 |
| 15 Dec | 2 | 111 | 91–137 | Moderate | 52 | 146 |
| 16 Dec | 3 | 116 | 94–139 | Moderate | 59 | 164 |
| 17–20 Dec | 4–7 | 111–114 | ~87–138 | Moderate | 48–57 | 146–159 |
| 21–28 Dec | 8–15 | 105–117 | ~82–142 | Moderate | 62–82 | 125–168 (*seasonal guidance*) |

For context, the observed ground AQI on 1–10 December 2026 was 99–161, with 161 on 10 Dec (`07_ground_truth_validation`).

## How much to trust each day (ground AQI, from phase 8)
| Lead | Expected MAE (AQI points) | Category correct |
|---|---|---|
| 1–3 days | ~17–18 with the live feed (~18–19 archive only), real weather forecasts | ~74 % |
| 4–7 days | ~18 (real weather forecasts) | ~73 % |
| 8–15 days | ~18 (cross-validated with observed weather) | ~73 % |

These numbers come from 10 months of ground data at one station. Short pollution spikes, such as a sudden rise to 200+, are usually **not** predicted.

## Operating it daily
Schedule `python 06_forecast/forecast_next_15_days.py --refresh` once a day, for example at 09:00 IST, with Windows Task Scheduler. Running it daily also builds the log of CPCB live snapshots that the 0-day model relies on.

For regular use, register for a free data.gov.in API key and set it as the `DATA_GOV_IN_API_KEY` environment variable. Without it, the public demo key is used, which is rate-limited.

Retrain regularly:
- **Calibration:** run `python 08_calibrated_forecast/train_calibration.py --latency 4` and then with `--latency 0`, monthly. It improves noticeably as ground data accumulates.
- **Stage 1:** `python run_pipeline.py --skip-download`, every few months.
