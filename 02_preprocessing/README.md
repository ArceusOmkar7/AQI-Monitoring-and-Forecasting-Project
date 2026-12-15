# Phase 2: Preprocessing and AQI computation

**Goal:** convert the raw hourly and point data into **one clean daily table**, with the official Indian AQI computed exactly as CPCB defines it.

- **Script:** `build_daily_dataset.py`
- **AQI logic:** `common/aqi.py`
- **Output:** `data/processed/daily_bhayli.csv` (1,592 days × 46 columns, 2022-08-05 → 2026-12-13)
- **Quality report:** `quality_report.json`

## 1. Pollutants: CPCB averaging rules
CPCB's National Air Quality Index (NAQI, 2014) needs specific averaging periods, and this pipeline applies them exactly:

| Pollutant | CPCB averaging | Implementation |
|---|---|---|
| PM10, PM2.5, NO₂, SO₂ | 24-hour mean | Mean of the 24 hourly values of the calendar day (IST) |
| O₃, CO | Maximum 8-hour running mean | 8-hour rolling mean (≥ 6 valid hours), then the daily maximum |
| CO unit | mg/m³ | CAMS gives µg/m³, so the values are divided by 1000 |

**Completeness rule:** a daily value is valid only if at least **18 of 24 hours (75 %)** exist, following the CPCB/US-EPA convention. Result: **0 invalid days**. The CAMS record has no gaps.

## 2. AQI calculation (`common/aqi.py`)
For each pollutant, the sub-index is a linear interpolation between CPCB breakpoints:

```
I = I_lo + (C − C_lo) × (I_hi − I_lo) / (C_hi − C_lo)
AQI = max(sub-indices)
```
The AQI is valid only if at least 3 pollutants are present and one of them is PM2.5 or PM10. The pollutant with the highest sub-index is stored as `prominent_pollutant`, and the CPCB category is stored as `aqi_category`:

| AQI | 0–50 | 51–100 | 101–200 | 201–300 | 301–400 | 401–500 |
|---|---|---|---|---|---|---|
| Category | Good | Satisfactory | Moderate | Poor | Very Poor | Severe |

Breakpoints (24-h for PM/NO₂/SO₂, 8-h for O₃/CO):

| Index | PM10 | PM2.5 | NO₂ | SO₂ | O₃ | CO (mg/m³) |
|---|---|---|---|---|---|---|
| 0–50 | 0–50 | 0–30 | 0–40 | 0–40 | 0–50 | 0–1.0 |
| 51–100 | 51–100 | 31–60 | 41–80 | 41–80 | 51–100 | 1.1–2.0 |
| 101–200 | 101–250 | 61–90 | 81–180 | 81–380 | 101–168 | 2.1–10 |
| 201–300 | 251–350 | 91–120 | 181–280 | 381–800 | 169–208 | 10.1–17 |
| 301–400 | 351–430 | 121–250 | 281–400 | 801–1600 | 209–748 | 17.1–34 |
| 401–500 | >430 | >250 | >400 | >1600 | >748 | >34 |

NH₃ and Pb are part of the NAQI but are not available from CAMS for India. This is allowed, because CPCB requires only 3 pollutants.

## 3. Weather: hourly to daily
| Daily column | How it is computed | Why it matters for air quality |
|---|---|---|
| `temp_mean/max/min` | mean / max / min of hourly 2 m temperature | photochemistry, mixing |
| `temp_range` | max − min | **Stability proxy:** a large range means clear nights and strong night-time inversions that trap pollutants |
| `rh_mean`, `dewpoint_mean` | daily mean | moisture, which drives monsoon washout and aerosol growth |
| `precip_sum` | daily sum (mm) | wet deposition (scavenging) |
| `pressure_mean` | daily mean (hPa) | high pressure means stagnant, sinking air |
| `cloud_mean`, `radiation_sum` | mean %, sum MJ/m² | photochemistry (O₃) |
| `wind_mean/max`, `gust_max` | daily mean / max (m/s) | **ventilation** (dilution) |
| `wind_u`, `wind_v`, `wind_dir` | **vector** mean of u/v components | Transport direction. Averaging angles directly is wrong: the mean of 350° and 10° is 0°, not 180°. |

## 4. Fires (waste and biomass burning): ISRO Bhuvan
ISRO Bhuvan (NRSC) active-fire detections (JPSS-1 VIIRS, 375 m) are counted per day within **25 km** (`fires_25km`) and **100 km** (`fires_100km`) of Bhayli, using haversine distances.

- **Missing days:** days on which Bhuvan has no data for India are set to **NaN (unknown), not 0**. That is 31 of 1,592 days: the 14 days from 30 Nov 2026, which Bhuvan has not yet published, plus 17 scattered gaps.
- **No fire radiative power:** Bhuvan doesn't publish FRP, so the old `fire_frp_100km` column (from NASA FIRMS) no longer exists.
- ⚠️ **Mainly a forest-fire product.** Before 2025, Bhuvan records **no detection within about 21 km of Bhayli** in any year. Most of its points are forest fires about 80 km away, in the Panchmahal and Narmada hills. From 2025 it also includes nearer, non-forest fires. The fire columns are therefore **not a consistent measure of local crop or waste burning** across the years (see `03_eda`). They are not used by the deployed model.

## 5. Calendar
`is_diwali`, `is_holi`, `is_uttarayan`, `is_navratri` and `diwali_window` (Diwali −2 to +3 days). The window captures the fireworks build-up and the residual smoke.

## 6. Output columns (`data/processed/daily_bhayli.csv`)
- **Pollutants:** `pm10, pm2_5, no2, so2, dust, aerosol_optical_depth, o3_8h, co_8h`
- **AQI:** `si_pm10, si_pm2_5, si_no2, si_so2, si_o3, si_co, aqi, prominent_pollutant, aqi_category`
- **Weather:** `temp_mean … wind_dir, temp_range`
- **Fires:** `fires_25km, fires_100km` (ISRO Bhuvan)
- **Calendar:** `is_diwali, is_holi, is_uttarayan, is_navratri, diwali_window`

## 7. Quality summary
| Check | Result |
|---|---|
| Days | 1,592 (2022-08-05 → 2026-12-13), continuous with no missing dates |
| Missing AQI | 0 days |
| Missing weather | 0 days |
| Missing fires | 31 days (days not yet published by Bhuvan, from 30 Nov 2026) |
| Duplicated timestamps | removed if any (none found) |
| Negative model outputs | clipped to 0 (applies to model predictions, not the data) |
