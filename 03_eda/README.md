# Phase 3: Exploratory Data Analysis (EDA)

**Goal:** understand how AQI behaves at Bhayli, what drives it, how far ahead it can be predicted, and what each dataset can and cannot tell us. These findings drive the feature and model choices in phases 4–8.

- **Script:** `eda.py`
- **Figures:** `figures/` (20 PNG files)
- **Tables:** `tables/` (CSV files plus `key_findings.json`)

**Datasets analysed** (after the source change of 14–15 Dec 2026):

| Dataset | Role | Figures |
|---|---|---|
| CAMS pollutants → CPCB AQI formula | Stage-1 target (model data, uncalibrated) | 01–08, 12–14 |
| ERA5 weather | Model features | 08–10 |
| **ISRO Bhuvan** fire alerts (NRSC) | Open-burning evidence (replaces NASA FIRMS) | 11, 16 |
| **IMD** gridded rainfall and temperature | Official check of ERA5 (replaces NASA POWER) | 15, 17, 18 |
| **CPCB Bapunagar** ground AQI | Calibration target (ground truth) | 12, 18, 19, 20 |

The NASA POWER and NASA FIRMS charts were removed with their datasets. The CPCB live feed (data.gov.in) has only 2 snapshots so far, too few to analyse; it is described in phases 1 and 8.

## Key findings at a glance
| # | Finding | Evidence | Consequence for the model |
|---|---|---|---|
| 1 | **There is a strong annual cycle.** CAMS AQI is highest in Oct–Apr and lowest in Jul–Aug (monsoon). The seasonal component carries about **84 %** of the variance of weekly AQI. | `03_monthly_seasonality.png`, `06_stl_decomposition.png` | Day-of-year sin/cos features and a climatology baseline |
| 2 | **Weather is the main short-term driver.** Spearman correlation with AQI: RH −0.68, rain −0.65, wind −0.61, temperature range +0.69. | `08_correlation_heatmap.png`, `09_weather_vs_aqi.png` | Use the weather of the target day (from a forecast) |
| 3 | **AQI is persistent, but only briefly better than climatology.** Autocorrelation is r = 0.84 at 1 day, 0.74 at 2, 0.60 at 7 and 0.52 at 15. A fair day-of-year climatology (other years only) gives r = **0.73**, so persistence beats it **only up to 2 days ahead**. | `07_acf_pacf.png`, `14_predictability_horizon.png` | Beyond 2 days, seasonal and weather information must carry the forecast. Lags plus rolling means are used. |
| 4 | **Wind direction matters.** SW monsoon winds bring clean marine air (mean PM2.5 20 µg/m³). N/NE/NW land winds carry pollution (37–44 µg/m³). | `10_wind_direction.png`, `tables/pollution_by_wind_sector.csv` | Wind u/v components as features |
| 5 | **Fires (ISRO Bhuvan) peak in March–May** (about 380 per month within 100 km in March), **but PM2.5 peaks in Nov–Jan**. Bhuvan is mainly a **forest-fire** product, with almost no detections within 25 km before 2025. | `11_fires.png`, `16_bhuvan_fire_data_quality.png` | Fires are secondary and not a consistent local measure. The phase 5 test confirms they add no skill. |
| 6 | **Diwali:** CAMS PM2.5 rises about 11 % on days 0 to +2. **CPCB ground PM2.5 at Diwali 2026 roughly doubled** (+95 % against the week before, with the highest values 5–9 days after). This is a single year with gaps, so treat it as indicative. | `12_diwali_effect.png` | `diwali_window` feature. The CAMS model underplays local festival emissions; calibration (phase 8) partly corrects the level. |
| 7 | **The weekday effect is very small** (±2 %). | `13_day_of_week.png` | The weekday feature is kept but is weak |
| 8 | **The trend is slightly upward** (+4.2 AQI/year, STL weekly), driven by O₃. PM10 fell from 52 to 44 µg/m³ between 2023 and 2026. | `05_year_over_year.png`, `06_stl_decomposition.png`, `tables/annual_means.csv` | Rolling 30/60-day means capture the level |
| 9 | **ERA5 agrees with IMD**, India's official gridded data: r = 0.95 (max temperature), 0.97 (min temperature), 0.74 (daily rain); rain/no-rain agreement 91 %. ERA5 is wetter (≈1,060 vs 800 mm/yr) and nights are ≈1 °C warmer. | `15_era5_vs_imd.png`, `17_imd_vs_era5_seasonal.png` | ERA5 is reliable for this site; its biases are systematic |
| 10 | **Rain cleans the air, on IMD data too.** Median CAMS AQI is 146 on dry days against 73–90 on rainy days. Median ground AQI is 100 on dry days against 80–88 on rainy days. | `18_aqi_by_imd_rain_class.png` | Target-day rainfall is a key forecast input |
| 11 | ⚠️ **The CAMS AQI is O₃-dominated** (1,551 of 1,592 days). **The ground AQI is CO/PM-dominated** (CO 159, PM10 78, PM2.5 51 days; O₃ never). On the same 2026 days, ground is mostly *Satisfactory* (165 days) while CAMS is mostly *Moderate* (169 days). | `04_…png`, `19_ground_aqi_overview.png` | The stage-1 output must be calibrated to the ground scale (phase 8) |
| 12 | **Ground AQI responds to the same weather drivers as CAMS, a little more weakly.** Spearman with temperature range is +0.64 (ground) vs +0.76 (CAMS); RH −0.59 vs −0.74; wind −0.58 vs −0.71. Ground PM2.5 tracks weather more closely than ground AQI (RH −0.72). | `20_ground_aqi_vs_weather.png` | Weather-driven stage 1 plus ground calibration is a sound design. The CO floor makes ground AQI less weather-sensitive. |

## Figures
| File | Dataset | What it shows |
|---|---|---|
| `01_aqi_timeseries.png` | CAMS | Daily AQI (uncalibrated) with CPCB category bands and a 30-day mean |
| `02_pollutant_timeseries.png` | CAMS | Six pollutants with 30-day means |
| `03_monthly_seasonality.png` | CAMS | AQI boxplots by month; mean sub-index of each pollutant by month |
| `04_prominent_pollutant_and_categories.png` | CAMS | Prominent pollutant per month; days in each AQI category |
| `05_year_over_year.png` | CAMS | Seasonal curves for each year overlaid |
| `06_stl_decomposition.png` | CAMS | STL decomposition of **weekly-mean** AQI (period 52 weeks) into trend, seasonal and residual parts |
| `07_acf_pacf.png` | CAMS | Autocorrelation and partial autocorrelation of AQI |
| `08_correlation_heatmap.png` | CAMS + ERA5 + Bhuvan | Spearman correlations between pollutants, weather and fires |
| `09_weather_vs_aqi.png` | ERA5 + CAMS | 8 weather variables vs AQI, coloured by month (rain on a symlog scale) |
| `10_wind_direction.png` | ERA5 + CAMS | Wind-direction frequency, and PM2.5 by wind sector |
| `11_fires.png` | Bhuvan | Map of fire detections within 25/100 km; monthly fires vs PM2.5 |
| `12_diwali_effect.png` | CAMS + CPCB | PM2.5 from −10 to +10 days around Diwali by year, plus CPCB ground 2026 |
| `13_day_of_week.png` | CAMS | Weekday deviation of AQI, NO₂ and CO |
| `14_predictability_horizon.png` | CAMS | Correlation of AQI with its value h days earlier vs a leave-one-year-out climatology |
| `15_era5_vs_imd.png` | ERA5 + IMD | Daily max/min temperature and rainfall: ERA5 vs IMD |
| `16_bhuvan_fire_data_quality.png` | Bhuvan | India-wide daily detections; distance of detections from Bhayli by year; yearly counts within 25 and 100 km |
| `17_imd_vs_era5_seasonal.png` | ERA5 + IMD | Monthly rainfall and temperature cycles; yearly temperature bias |
| `18_aqi_by_imd_rain_class.png` | IMD + CAMS + CPCB | AQI by IMD rainfall class (no rain → moderate) |
| `19_ground_aqi_overview.png` | CPCB + CAMS | Ground AQI 2026 vs CAMS; ground AQI by month; ground prominent pollutant; category days ground vs CAMS |
| `20_ground_aqi_vs_weather.png` | CPCB + ERA5 + IMD | Spearman correlation of ground AQI, ground PM2.5 and CAMS AQI with weather on the same days |

## Key numbers
**CAMS AQI, category days:** Good 20 · Satisfactory 456 · Moderate 1,015 · Poor 99 · Very Poor 2 · Severe 0

**CAMS monthly mean AQI:** Jan 140 · Feb 150 · **Mar 177 · Apr 175** · May 153 · Jun 97 · **Jul 73 · Aug 72** · Sep 107 · Oct 161 · Nov 152 · Dec 138

**CPCB ground monthly mean AQI (2026):** Feb 154 · Mar 107 · Apr 112 · May 99 · Jun 88 · Jul 95 · **Aug 79** · Sep 87 · Oct 111 · **Nov 131** · Dec 121. January has only 2 days (321), so it is not representative.

**Monthly mean PM2.5 (µg/m³):** CAMS peaks in **Jan (50) and Nov (48)**. Ground 2026 peaks in **Feb (73), Dec (66) and Nov (62)**. Both are lowest in Jul–Aug.

## Weather check: ERA5 vs IMD (2022-08 → 2026-12, 1,587 days)
| Variable | Pearson r | Mean bias (ERA5 − IMD) | Note |
|---|---|---|---|
| Max temperature | **0.95** | +0.06 °C | Essentially no bias. ERA5 is ≈1 °C hotter in Apr–May and ≈1 °C cooler in Sep–Oct. |
| Min temperature | **0.97** | +1.06 °C | ERA5 nights are warmer, most in winter (+1.6 to +2.0 °C in Dec–Feb). The yearly bias ranges from +0.3 to +1.7 °C because IMD's temperature grid is coarse: 1.0° to 2025, 0.5° in 2026. |
| Daily rainfall | **0.74** | +0.72 mm/day | Same rain/no-rain class (≥ 2.5 mm) on **91 %** of days. ERA5 total ≈1,060 mm/yr vs IMD 800 mm/yr; the difference is mostly Jul–Sep. |

**Rainfall-day convention.** IMD's rainfall for date D is the 24 hours **ending** at 08:30 IST on D, so ERA5 is summed over the same window. This was confirmed from the data: r = 0.74, against 0.58 for the calendar day and 0.51 for the 24 hours starting at 08:30 on D. For chart 18, IMD rain of date D is assigned to day D−1, when it actually fell.

**Conclusion.** ERA5 reproduces IMD's day-to-day weather well. Its biases are systematic and seasonal, so the tree models absorb them, and they don't affect the forecast.

## AQI by IMD rainfall class (chart 18)
| IMD class (mm/day) | Days | Median CAMS AQI | Ground days (2026) | Median ground AQI | Median ground PM2.5 |
|---|---|---|---|---|---|
| No rain (< 0.1) | 1,202 | 146 | 232 | 100 | 45 |
| Very light (0.1–2.4) | 158 | 90 | 25 | 88 | 27 |
| Light (2.5–15.5) | 145 | 77 | 19 | 80 | 28 |
| Moderate (15.6–64.4) | 82 | 73 | 11 | 86 | 24 |

There were no "heavy" (≥ 64.5 mm) days at this grid point. Ground PM2.5 roughly **halves** on rainy days. Ground AQI falls less, because CO, which rain doesn't wash out, keeps it near 80–100.

## Fires: what ISRO Bhuvan can and cannot show (charts 11, 16)
| Year | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|
| Detections within 100 km | 781 | 625 | 1,223 | 479 | 615 | 552 | 1,118 | 1,573 |
| Detections within 25 km | 0 | 1 | 0 | 0 | 0 | 0 | 22 | 68 |
| Nearest detection (km) | 36.5 | 21.0 | 26.0 | 33.1 | 25.2 | 26.1 | 8.4 | 4.2 |

- **Seasonality is clear:** fires within 100 km peak in **March, April and May** and are nearly zero in the monsoon. India-wide detections show the same pre-monsoon peak every year.
- ⚠️ **Not a consistent measure of local burning.** Bhuvan's archive is a **forest-fire** product. Before 2025 the nearest detection to Bhayli was 21–37 km away every year, and the median distance is about 80 km (the Panchmahal and Narmada forests). From 2025 nearer, non-forest points appear. Year-to-year *trends* therefore reflect the product, not real changes in crop or waste burning.
- **Correlation with AQI:** the Spearman correlation of `fires_100km` with AQI is **0.45**, mostly because both peak in the dry season (Mar–May). It is not evidence of cause and effect.

## Ground truth vs CAMS (charts 19, 20)
- **The ground AQI is flatter:** usually 80–120, with short spikes (Feb, Oct, Nov 2026). The CAMS AQI runs 30–80 points higher in the dry season because of its O₃.
- **Prominent pollutant on the ground:** **CO in the monsoon and most other months**, **PM10 in Mar–Apr** (dust), and **PM2.5 in winter** (Nov–Feb).
- **Same weather sensitivity:** ground and CAMS react to the same weather (stable, dry, calm days are worse), so a weather-driven forecaster calibrated to the ground level is appropriate. This is the design used in phase 8.

## ⚠️ Data-quality note: ozone dominates the CAMS AQI
In the CAMS data the daily AQI is set by O₃ on 97 % of days, and its 8-hour O₃ peaks are highest in March–April, which is why the CAMS AQI peaks then. The CPCB ground AQI is set by CO and PM, never by O₃ (chart 19). The absolute CAMS AQI is therefore **not** the official AQI. It is used only as the stage-1 signal, and phase 8 calibrates it to the CPCB ground scale.

## Methodology notes (changes made in the strict review of 15 Dec 2026)
- **STL decomposition** is now run on **weekly means** (period 52, seasonal smoother 13). The earlier daily version (period 365, only ~4 cycles) let the seasonal component absorb daily noise and overstated it.
- **The climatology line in chart 14** now uses **other years only** (leave-one-year-out). The earlier in-sample version (r = 0.81) was leaky.
- Charts 04, 09, 18 and 19 got readability fixes: legend placement, colour bar, rainfall symlog axis, empty classes removed, and months with fewer than 5 days left out of the box plot.
