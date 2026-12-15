# data/

| Folder | Content | Created by |
|---|---|---|
| `raw/air_quality_cams/` | Hourly CAMS pollutants for Bhayli, one CSV per year, plus `metadata.json` (source, units, grid point) | `01_data_collection/fetch_air_quality.py` |
| `raw/weather_era5/` | Hourly ERA5 weather, one CSV per year, plus `metadata.json` | `01_data_collection/fetch_weather.py` |
| `raw/weather_imd_gridded/` | IMD gridded rainfall and max/min temperature (archive `.grd` files, real-time files, and `imd_daily_bhayli.csv` with the values at Bhayli), the official Indian cross-check of ERA5 | `01_data_collection/fetch_imd_gridded.py` |
| `raw/fires_isro_bhuvan/` | ISRO Bhuvan (NRSC) fire detections within 100 km of Bhayli (2019–2026), per-date India-wide coverage, download log | `01_data_collection/fetch_fires_bhuvan.py` |
| `raw/calendar/` | Festival dates | `01_data_collection/build_calendar.py` |
| `raw/weather_forecast_archive/` | Real forecasts for 2026 issued 1–7 days before each day (used for the realistic evaluation) | `05_modeling/realistic_weather_evaluation.py` |
| `raw/weather_forecast_live/` | Each 16-day weather forecast used for a live AQI forecast | `06_forecast/forecast_next_15_days.py` |
| `raw/ground_cpcb_openaq/` | CPCB Bapunagar station: raw daily OpenAQ files (`bapunagar/*.csv.gz`) and `bapunagar_hourly.csv` | `01_data_collection/fetch_ground_openaq.py` |
| `raw/ground_cpcb_live/` | Log of CPCB real-time AQI feed snapshots (data.gov.in), as 24-hour sub-indices per pollutant | `01_data_collection/fetch_ground_live_cpcb.py` |
| `processed/daily_bhayli.csv` | **The stage-1 modelling table**: one row per day with CAMS pollutants, AQI, weather, fires and festivals | `02_preprocessing/build_daily_dataset.py` |
| `processed/ground_bapunagar_daily.csv` | Ground daily pollutants and CPCB AQI (2026) | `07_ground_truth_validation/validate_ground_truth.py` |
| `processed/mos_training_rows_{aqi,pm2_5}_latency_{0,4}d.csv` | Stage-2 training rows: stage-1 forecast, ground features and target, for each ground-data delay | `08_calibrated_forecast/train_calibration.py` |

Raw files are **never edited by hand**. To update them, re-run the download scripts.

The team's own files are in `../my_datasets/` and are read in place:
- `KHJ230_Vadodara_data_2017_2026_1/`: the data pack;
- `Vadodara Rera Projects - Vadodara Projects.csv`: your GujRERA file.

The superseded NASA POWER and NASA FIRMS files are kept in `../_superseded/`. They are no longer used.
