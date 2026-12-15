# KHJ230 data pack: Vadodara, 2017 to Dec 2026

Main file: `vadodara_daily_2017_2026.csv`. One row per day (1 Jan 2017 – 12 Dec 2026), 100 columns. `coverage_by_column.csv` lists the first date, last date and share of days filled for every column.

Area: Vadodara city box 22.15–22.45 N, 73.05–73.32 E (weather and model data at the centre point 22.307 N, 73.181 E). Fires use a wider box, 21.8–22.8 N, 72.7–73.7 E.

## What is in it

### Air quality (targets)

| Columns | Source | Covers |
|---|---|---|
| `bapunagar_*`: PM10, PM2.5, NO2, SO2, NO, CO (8 h max), O3 (8 h max), AQI computed with CPCB rules, prominent pollutant | CPCB Bapunagar CAAQMS via OpenAQ archive (location 6221294). Hourly file in raw_sources | 30 Jan – 10 Dec 2026 |
| `vadodara_bulletin_aqi`, prominent pollutant | CPCB daily AQI bulletin | 31 Jan – 25 Oct 2026 |
| `nandesari_*`: PM10, PM2.5, NO2, SO2, CO, computed AQI; hourly AQI mean/max; bulletin AQI | CPCB via OpenAQ (location 8171), Vonter dataset, CPCB bulletin | Feb 2020 – Dec 2026, gappy |
| `ahmedabad_bulletin_aqi`, `ankleshwar_bulletin_aqi` | CPCB bulletin | 2017 / 2019 – Oct 2026 |
| NAMP yearly SO2, NO2, PM10, PM2.5 per station (separate file) | CPCB NAMP annual data | 2017–2020 by station, 2021 city average |

### Satellite and model air quality

| Columns | Source | Covers |
|---|---|---|
| `s5p_no2_umol_m2`, `s5p_so2_umol_m2`, `s5p_co_mmol_m2`, `s5p_hcho_umol_m2`, `s5p_aerosol_index` | Sentinel-5P via Earth Engine (city-box mean of each overpass) | mid/late 2018 – Dec 2026, about 70–85% of days |
| `modis_maiac_aod055` | MODIS MAIAC 1 km aerosol optical depth via Earth Engine | 2017 – Dec 2026, 68% of days |
| `merra2_aod_550`, `merra2_aod_840` | MERRA-2 via NASA POWER | 2017 – Sep 2026 |
| `cams_*`: PM10, PM2.5, NO2, SO2, CO, O3, AOD, dust | CAMS model via Open-Meteo | Aug 2022 – Dec 2026 |

### Drivers

| Group | Columns | Source | Covers |
|---|---|---|---|
| Weather | temp, humidity, dew point, rain, pressure, cloud, wind (speed, direction, u, v, gusts), solar, boundary layer height | ERA5 via Open-Meteo | 2017 – 9 Dec 2026 |
| Vehicles | monthly new registrations: total, BS-VI, diesel, petrol, EV, CNG | Vahan, Vadodara RTO (GJ6): dashboard for 2017–2021, India Data Portal for 2022–2026 | Jan 2017 – Sep 2026 |
| Construction | active GujRERA projects per day (all, VMC-tagged), new projects per month | GujRERA public search | all years |
| Govt tenders | VMC awarded tenders per financial year: total, water, drainage, road, building | nProcure (347 tenders) | FY 2023-24 – 2026-27 |
| Land cover | yearly share of built-up, trees, crops, bare, water, grass | Dynamic World via Earth Engine | 2017–2026 |
| Green cover | monthly mean NDVI (cloud-masked) | Sentinel-2 via Earth Engine | 2017–2026, monsoon months often empty |
| Night lights | monthly mean radiance | VIIRS via Earth Engine | 2017 – Sep 2026 |
| Fires | `firms_ee_fire_area_index` (daily, 2017–2026); VIIRS fire counts and FRP (2017–2025) | NASA FIRMS via Earth Engine and direct download | 2017 – Dec 2026 |
| Population | WorldPop total for the city box; straight-line trend after 2020 | WorldPop | 2017–2020 (trend after) |
| Calendar | weekday, weekend, Gujarat holidays, days from Diwali, Uttarayan, COVID lockdown, season | `holidays` package | all |

Static layers in `spatial/`: elevation (Copernicus DEM 30 m), land cover (ESA WorldCover 2020, 2021), population rasters, OSM roads and industrial areas (GeoJSON), summaries.

`raw_sources/`: hourly weather, hourly CAMS, Bapunagar and Nandesari hourly pollutants, bulletins, fires, Vahan 2017–2026, GujRERA projects, VMC tenders, NAMP, AOD, Earth Engine exports (satellite daily, Dynamic World, NDVI/night lights).

## Read before using

- **Real Vadodara ground data starts in 2026.** Before that, use PM10 from NAMP (yearly) and satellite/model layers. Nandesari is an industrial station and tracks the city loosely (r = 0.48 with Vadodara's 2026 AQI).
- **Bapunagar gas units:** OpenAQ labels NO2/SO2/NO/CO as ppb until 7 Dec 2026, but the values are CPCB's native units (µg/m³; CO in mg/m³). Read that way, the computed AQI matches CPCB's bulletin (r = 0.94, mean gap 1 point). CO drives the AQI on about half the days. Worth asking CPCB.
- **Satellite vs ground:** Sentinel-5P NO2 correlates 0.48 with Bapunagar NO2. MODIS AOD correlates 0.74 with MERRA-2 AOD but only 0.31 with Bapunagar PM10. Good for trends, weak as a stand-in for ground PM.
- **Sentinel-5P SO2 and HCHO are noisy** over a small city box (negative values appear). Use monthly means, not daily values.
- **Night lights dip in monsoon months** because of cloud, not real change.
- **Fire index units:** `firms_ee_fire_area_index` is fire-pixel area from the Earth Engine FIRMS layer, not a count of detections. It is consistent across all years; the VIIRS counts stop at 2025.
- **WorldCover 2020 vs 2021** differences are mostly a method change, not real land change. Use Dynamic World for trends.
- **Tenders:** only the financial year is known. Many are re-invites, and road works barely appear.
- **GujRERA:** pre-2017 projects appear only if still ongoing in 2017. About a third have no PIN code. Contact details left out on purpose.
- **NAMP numbers** were copied from published tables. Spot-check before citing.

## Still missing

| Item | How to get it |
|---|---|
| Hourly Vadodara city data before 2026 | Ask CPCB/GPCB/VMC (visit-report question 9); VMC smart-city sensors |
| NAMP daily samples, NAMP 2022+, VMC "Air Quality data 2017–2020" | GPCB annual reports; ask VMC |
| Census 2011 ward data, GHSL population | Manual download |
| Road-works tenders | Other VMC/R&B portals |
