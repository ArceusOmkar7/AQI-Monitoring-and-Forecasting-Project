# Phase 9: Pollution drivers and hotspots around Bhayli

**Goal:**
1. Test whether the team's extra drivers improve the forecaster.
2. Assemble the **evidence on pollution sources around Bhayli** that the Environmental Remedy Recommendation Module will use.

| Script | Purpose |
|---|---|
| `hotspot_analysis.py` | Source evidence on construction, the ground pollutant signature, vehicles, roads and industry, land cover, burning (ISRO Bhuvan), and tenders → `figures/`, `tables/`, `tables/evidence.json` |
| `driver_feature_tests.py` | Ablation of boundary-layer height (BLH) and the slow drivers in the stage-1 forecaster → `tables/driver_feature_tests*.csv` |

## A. Do the extra drivers improve the forecast?
Stage-1 LightGBM, mean MAE over h = 1, 3, 7, 15:

| Feature set | AQI validation 2025 | AQI test 2026 | PM2.5 validation | PM2.5 test |
|---|---|---|---|---|
| Phase 5 baseline | 12.50 | 16.91 | 8.30 | 7.63 |
| + BLH | 12.34 | 16.99 | 8.20 | 7.59 |
| + slow drivers (RERA active projects, vehicle registrations, NDVI) | 12.57 | 17.01 | 8.48 | 7.56 |
| + both | 12.57 | 16.86 | 8.23 | 7.61 |

**Result: there is no meaningful gain.** Every difference is under 2 %, inside run-to-run noise, so the forecaster is **unchanged**.

| Driver | Why it doesn't help |
|---|---|
| **BLH** | Its information is already carried by temperature range, wind and radiation |
| **Construction, vehicles, NDVI** | They change over months or years, not days. They are also invisible to CAMS, whose regional model doesn't know about individual construction sites. |

Their effect on *local* pollution shows up instead in the ground data (section B) and in the **calibration level**. That makes them inputs for the **remedy module**, not for the daily forecaster.

## B. Source evidence for Bhayli
### 1. Construction: Bhayli is Vadodara's #1 development hotspot
| Evidence | Value |
|---|---|
| Your GujRERA file (770 projects approved Apr 2023 – Dec 2026) | **Bhayli is #1 by area: 60 projects (7.8 % of the city)**, ahead of Kapurai (35) and Bil (32). Of these, 28 are residential, 25 mixed development and 7 commercial. |
| Team GujRERA file (2,956 projects, 2017–2026) | **PIN 391410 (Bhayli) is #1 of all PIN codes, with 211 projects** |
| Active projects in Bhayli | 73 (Jan 2017) → peak of about 120 (2019) → 51 (late 2023) → **87 (Dec 2026)**. A new construction wave has been running since 2024, even as the city total falls. |
| Bhayli's share of active city projects | **7.3 %** (Dec 2026) |

### 2. Ground pollutant signature (CPCB Bapunagar, 2026)
| Evidence | Value | Reading |
|---|---|---|
| **PM10/PM2.5 ratio** | median **2.09**; **above 2 from April to September** | Coarse particles dominate: road dust, construction dust, resuspended soil |
| Days with PM10 > 100 µg/m³ (NAAQS 24-hour limit) | **84 of 288**, in Feb–May (54) and Oct–Nov (23), none in Jun–Aug | Dust is the most frequent exceedance; rain suppresses it |
| Days with PM2.5 > 60 µg/m³ (NAAQS) | **60 of 288**, from October to April, peaking in Nov (14) and Feb (12) | Driven by winter–spring stagnation |
| Prominent pollutant | CO 159 days · PM10 78 · PM2.5 51 | **Combustion (traffic) plus dust** |
| Daily cycle | PM and NO₂ peak at **7–9 am** and, most strongly, **8–10 pm** | Traffic rush hours, plus the shallow night-time mixing layer |

### 3. Traffic (Vahan, Vadodara RTO GJ6)
| Evidence | Value |
|---|---|
| New registrations per year | 125,566 (2017) → **146,024 (2025)**, up 16 %. There was a dip in 2020–21 (COVID). |
| Electric share of new vehicles | 0.1 % (2019) → 4.6 % (2022) → **8.8 % (2026, Jan–Sep)** |
| Diesel share | 11.1 % (2017) → 9.4 % (2026) |

Note that Vahan renamed its fuel classes in 2024–25 ("Pure EV", "Petrol(E20)"). The analysis groups them by keyword, so the trend is not broken.

### 4. Roads and industry (OpenStreetMap)
| Evidence | Value |
|---|---|
| Road density within 3 km of Bhayli | **17.2 km/km²**, against 7.6 for the whole Vadodara box. Major roads: 1.28 vs 0.89 km/km². |
| Industrial areas | 3 within 5 km (nearest 3.7 km, towards the city), **27 within 10 km**, including GSFC and other chemical units at about 9 km |

### 5. Land cover, greenery and urban activity (satellite, Vadodara box)
| Evidence | 2017 | 2026 |
|---|---|---|
| Built-up share (Dynamic World) | 24.6 % | **31.6 %** |
| Tree share | 13.4 % | 17.2 % |
| Cropland share | 56.3 % | 45.9 % |
| Dry-season NDVI (Sentinel-2) | 0.414 | 0.424 (flat) |
| Night-light radiance (VIIRS, 2017 → 2025) | 6.9 | **11.1** (+60 %) |

Cropland is being converted to built-up land. Tree cover has *not* fallen at city scale, but this box-level average cannot see local tree loss at Bhayli construction sites. That would need a Bhayli-specific Sentinel-2 analysis.

### 6. Open burning (ISRO Bhuvan fire alerts, JPSS-1 VIIRS 375 m)
| Evidence | Value |
|---|---|
| Fires within 100 km per year | 781 (2019), 625, 1,223, 479, 615, 552, 1,118 (2025), **1,573 (2026, to 29 Nov)** |
| Fires within 25 km per year | **0–1 per year in 2019–2024**, then 22 (2025) and 68 (2026) |
| Fires within 10 km per year | 0 in 2019–2024, then 9 (2025) and 14 (2026) |
| Seasonality (100 km) | Peak in **March–May**, nearly zero in the monsoon |

⚠️ **What Bhuvan can and cannot show near Bhayli.** Bhuvan's archive is a **forest-fire** product. Up to 2024 it records essentially **no fires within 25 km of Bhayli**, an area with no forest. Most of its points are forest fires about 80 km away, in the Panchmahal and Narmada hills. From 2025 the product also includes nearer, non-forest points. So:
- **Regional seasonal timing can be read from it:** pre-monsoon burning in March–May.
- **Local crop and waste burning around Bhayli, and its trend over time, cannot be measured from it.** The jump after 2025 is mostly a change in the product, not in actual burning.
- The earlier NASA FIRMS data (S-NPP and MODIS, which include non-forest fires) had shown about 170–280 fires a year within 25 km. That data is kept in `_superseded/` for reference only.
- Bhuvan's agricultural-fire layer was also checked: it holds only the latest few satellite passes and no history for Gujarat.

### 7. VMC tenders (nProcure, FY 2023-24 to 2026-27)
| Evidence | Value |
|---|---|
| 347 awarded tenders | Mostly water (181) and drainage (75). Only **10 are road tenders**, so this list can't measure road works. |
| Mentions of Bhayli | 6 |

Award dates and values are not public, so the tenders can't be turned into a time series. They are useful only as qualitative evidence of where civic works are happening.

## C. Summary for the remedy module
| Source | Strength of evidence near Bhayli | When it matters | Candidate remedies to evaluate |
|---|---|---|---|
| **Construction dust** | **Strong**: #1 RERA hotspot, PM10/PM2.5 > 2, PM10 exceedances on 84 days | PM10 exceedances Feb–May and Oct–Nov (dry months) | Wind barriers and covering, water sprinkling, wheel-wash, enforcing CPCB/MoEFCC construction dust rules |
| **Road dust and traffic** | **Strong**: CO-dominated AQI, rush-hour peaks, dense roads, vehicle fleet up 16 % | 7–9 am, 8–10 pm, winter | Mechanical road sweeping, paved shoulders, signal timing, public transport, faster EV uptake |
| **Open and waste burning** | **Medium, local level unknown**: regional fires peak in Mar–May (Bhuvan), but Bhuvan's forest-focused archive cannot measure local burning around Bhayli (see section 6) | Mar–May | Waste-collection coverage, burning enforcement, residue management. A local survey or field reports are needed to size it. |
| **Winter stagnation** | **Strong**: PM2.5 > 60 from Oct to Apr, peaking Nov and Feb (meteorology) | Oct–Apr nights | Forecast-triggered measures, e.g. restrict construction on forecast "Poor" days |
| **Industry** | **Moderate**: 27 industrial sites within 10 km, but SO₂ is low on the ground (7 µg/m³) | Year round | Not a primary local driver from current evidence |
| **Green cover** | City trees stable; local loss unknown | – | Green buffers along major roads and around construction sites |
