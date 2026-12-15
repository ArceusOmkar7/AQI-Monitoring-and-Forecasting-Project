# Phase 7: Ground-truth validation (CPCB data vs CAMS)

**Goal:** check the team's data pack, establish a trustworthy **ground-truth AQI** for Vadodara, and measure exactly how far the CAMS-based data used in phases 1–6 is from it.

- **Script:** `validate_ground_truth.py`
- **Shared logic:** `common/ground.py`
- **Ground download:** `01_data_collection/fetch_ground_openaq.py`
- **Outputs:**
  - `figures/` (6 figures)
  - `tables/` (CSV files plus `key_findings.json`)
  - `data/processed/ground_bapunagar_daily.csv`

## 1. Ground-truth source
| Item | Value |
|---|---|
| Station | **Bapunagar, Vadodara** CAAQMS. This is a CPCB continuous station run by Nexteng Enviro, and **the station behind CPCB's official "Vadodara" AQI bulletin** (bulletin station count = 1). |
| Location | 22.3202° N, 73.2163° E, **9.8 km east of Bhayli** |
| Access | OpenAQ public archive on AWS S3 (location 6221294). **No API key is needed.** Data arrives with a ~3–4 day delay. |
| Period | 30 Jan 2026 → 10 Dec 2026, at 15-minute resolution. That gives 6,960 hourly rows and **288 days with a valid AQI**. |
| Pollutants | PM10, PM2.5, NO₂, SO₂, NO, NOx, CO, O₃, plus temperature, RH and wind |

Our download script fetched the data directly from OpenAQ. It reproduces the team pack's hourly file exactly (6,960 rows), and our AQI agrees with the team's computed AQI to within 0.9 points on average.

## 2. Checks on the team's data
| Check | Result |
|---|---|
| **Our AQI recomputed from raw hourly data vs the CPCB official daily bulletin** | r = **0.936**, mean difference **+1.8**, MAE **6.8** AQI, same category on **86 %** of 245 days. The ground AQI is reliable. |
| **Unit labels.** OpenAQ labels the gases "ppb" until 7 Dec 2026 and µg/m³ from 8 Dec. | The values are **CPCB native units** (µg/m³; CO in mg/m³), not ppb. CO at "2 ppb" is physically impossible, since normal air holds hundreds of ppb. There is also **no jump** across the label change (CO 2.18 → 2.15). See `02_unit_switch_continuity.png`. The team's interpretation is confirmed. |
| **Ground O₃** | 8-hour maximum of about 6.5 µg/m³. This is **implausibly low** for an Indian city, which suggests an analyser or calibration problem. It never sets the AQI, so the AQI is unaffected, but **do not use the ground O₃ values**. |
| **Weather point** | Our ERA5 data at Bhayli vs the team's ERA5 at the city centre: r = 0.96 (temperature), 0.97 (RH), 0.94 (wind). Effectively the same grid cell. |
| **NAMP 2017–2021** | City averages were computed from the station annual means. The README says these were copied from published tables, so spot-check them before citing. |

## 3. How far is CAMS from ground truth? (2026, ~288 days)
| Variable | Ground mean | CAMS mean | Ground ÷ CAMS | Correlation r |
|---|---|---|---|---|
| PM2.5 (µg/m³) | 44.8 | 29.4 | **1.52** | **0.77** |
| PM10 (µg/m³) | 88.4 | 41.9 | **2.11** | 0.57 |
| NO₂ (µg/m³) | 11.2 | 17.9 | 0.63 | 0.41 |
| SO₂ (µg/m³) | 7.2 | 11.1 | 0.65 | 0.16 |
| CO 8-h (mg/m³) | 1.98 | 0.47 | **4.24** | 0.40 |
| O₃ 8-h (µg/m³) | 6.5 | 121.3 | 0.05 | 0.59 |
| **AQI** | **105.8** | **136.5** | 0.78 | 0.59 |

**Which pollutant sets the AQI (days)**

| | CO | PM10 | PM2.5 | O₃ |
|---|---|---|---|---|
| Ground (Bapunagar) | **159** | 78 | 51 | 0 |
| CPCB bulletin | **124** | 89 | 52 | 0 |
| CAMS 2026 | 0 | 1 | 7 | **339** |

**What this means**
1. **CAMS gets the timing right but the level and the cause wrong.** PM2.5 correlates well (r = 0.77), so CAMS captures the *timing* of pollution episodes. But it underestimates PM10 by half, because it misses road dust, construction dust and resuspension, and underestimates CO by a factor of 4, because it misses local traffic and combustion.
2. **The CAMS AQI is too high for the wrong reason.** CAMS's surface O₃ is high, which pushes its AQI about 30 points above ground in the dry season (Oct–May). At the ground, the AQI is set by **CO and PM**.
3. **The phase 1–6 forecaster forecasts the CAMS-scale AQI well**, with R² = 0.74 against CAMS. Its output must therefore be **calibrated to the ground scale**. That is done in phase 8.

**Monthly means, 2026**

| Month | Ground PM10 | CAMS PM10 | Ground AQI | CAMS AQI |
|---|---|---|---|---|
| Feb | 125 | 58 | 154 | 176 |
| Apr | 115 | 40 | 112 | 175 |
| Jul | 59 | 32 | 95 | 78 |
| Oct | 100 | 48 | 111 | 186 |
| Nov | 98 | 45 | 131 | 163 |

## 4. Long-term level check (annual means, µg/m³)
| | NAMP 2017–21 (manual stations) | CAMS 2023–25 | Ground 2026 |
|---|---|---|---|
| PM10 | 125.9 | 48.2 | 88.4 |
| PM2.5 | 38.0 | 31.2 | 44.8 |
| NO₂ | 22.0 | 19.4 | 11.2 |
| SO₂ | 17.0 | 11.9 | 7.2 |

The NAMP manual stations, like the 2026 ground station, show PM10 at roughly **2–2.5 times the CAMS value**. So the CAMS PM10 underestimate is long-standing, not specific to 2026. NAMP PM10 by year was: 2017: 108, 2018: 188, 2019: 131, 2020: 92 (COVID year), 2021: 111.

The CPCB 2017–2021 data you offered is covered by this NAMP file in the pack, so nothing more is needed.

## 5. Figures
| File | What it shows |
|---|---|
| `01_ground_aqi_vs_cpcb_bulletin.png` | Our recomputed ground AQI matches the official bulletin |
| `02_unit_switch_continuity.png` | Proof that the "ppb" labels were wrong |
| `03_cams_vs_ground_scatter.png` | CAMS vs ground for 6 pollutants and AQI |
| `04_aqi_cams_vs_ground_timeseries.png` | 2026 AQI: CAMS vs ground |
| `05_monthly_cams_vs_ground.png` | Monthly PM10, PM2.5 and AQI |
| `06_long_term_level_check.png` | NAMP vs CAMS vs ground levels |
