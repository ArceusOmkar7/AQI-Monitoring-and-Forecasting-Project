# _superseded/: data sources replaced by Indian sources

These files are **not used by the pipeline any more**. They are kept so that earlier results can be traced.

| Old source | Old role | Replaced by | Date |
|---|---|---|---|
| NASA POWER daily weather (`data_raw/weather_nasa_power/`) | Independent cross-check of ERA5 weather | **IMD gridded rainfall and temperature** (India Meteorological Department, Pune): `01_data_collection/fetch_imd_gridded.py` | 2026-12-14 |
| NASA FIRMS active fires, MODIS + VIIRS S-NPP (`data_raw/fires_nasa_firms/`, `scripts/fetch_fires_nasa_firms.py`) | Fire (open-burning) counts for EDA, the fire ablation test and remedy evidence | **ISRO Bhuvan fire alerts** (NRSC), JPSS-1 VIIRS 375 m: `01_data_collection/fetch_fires_bhuvan.py` | 2026-12-14 |

Neither source was a feature of the deployed forecasting model, so replacing them does not change forecast accuracy. This was verified by retraining; see `05_modeling/README.md`.

The team data pack (`my_datasets/`) still contains its own NASA FIRMS file. The pipeline no longer reads it.
