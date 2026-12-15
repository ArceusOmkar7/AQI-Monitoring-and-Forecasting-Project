"""Shared configuration for the KHJ230 AQI forecasting pipeline.

Every script imports its paths and constants from here so the whole
pipeline stays consistent.
"""
from pathlib import Path

# ---------------------------------------------------------------- paths
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"

RAW_AQ = RAW / "air_quality_cams"
RAW_WEATHER = RAW / "weather_era5"
RAW_IMD = RAW / "weather_imd_gridded"          # IMD Pune gridded rainfall / temperature
RAW_FIRES = RAW / "fires_isro_bhuvan"          # ISRO NRSC Bhuvan active-fire alerts
RAW_GROUND_LIVE = RAW / "ground_cpcb_live"     # CPCB real-time AQI feed (data.gov.in) snapshots
RAW_FORECAST = RAW / "weather_forecast_live"
RAW_CALENDAR = RAW / "calendar"

# Team-provided data pack (kept in place, read-only)
TEAM = ROOT / "my_datasets"
TEAM_PACK = TEAM / "KHJ230_Vadodara_data_2017_2026_1"
TEAM_RAW = TEAM_PACK / "raw_sources"
TEAM_RERA_FILE = TEAM / "Vadodara Rera Projects - Vadodara Projects.csv"

# CPCB Bapunagar CAAQMS (Vadodara's only continuous station), OpenAQ location id
BAPUNAGAR_OPENAQ_ID = 6221294
GROUND_LATENCY_DAYS = 4   # OpenAQ public archive lags ~3-4 days behind real time
BHAYLI_PINCODE = 391410

GROUND_DIR = ROOT / "07_ground_truth_validation"
CALIB_DIR = ROOT / "08_calibrated_forecast"
DRIVERS_DIR = ROOT / "09_drivers_and_hotspots"
RAW_GROUND = RAW / "ground_cpcb_openaq"

EDA_DIR = ROOT / "03_eda"
FE_DIR = ROOT / "04_feature_engineering"
MODEL_DIR = ROOT / "05_modeling"
FORECAST_DIR = ROOT / "06_forecast"

# ---------------------------------------------------------------- location
# Bhayli, Vadodara (OpenStreetMap / Nominatim centroid of the Bhayli locality)
SITE_NAME = "Bhayli, Vadodara, Gujarat"
LAT = 22.2905
LON = 73.1270
TIMEZONE = "Asia/Kolkata"

# Radii (km) used for spatial aggregation of point data such as fires.
# 25 km  ~ Vadodara urban agglomeration + immediate rural belt (local sources)
# 100 km ~ regional airshed: one day of transport at a typical 1-2 m/s
#          winter wind (86-173 km/day), covering Anand, Bharuch, Panchmahal.
FIRE_RADII_KM = (25, 100)

# ---------------------------------------------------------------- time span
# CAMS global atmospheric composition data in Open-Meteo starts 2022-08-04.
START_DATE = "2022-08-05"

# ---------------------------------------------------------------- forecasting
HORIZON_DAYS = 15
SEED = 42

# Chronological split (no shuffling for time series)
TRAIN_END = "2025-06-30"   # training: 2022-08 .. 2025-06
VALID_END = "2025-12-31"   # validation: 2025-07 .. 2025-12 (model/feature selection)
# test: 2026-01-01 .. last available day (fully held out, used once)

for _p in (RAW_AQ, RAW_WEATHER, RAW_IMD, RAW_FIRES, RAW_FORECAST, RAW_CALENDAR, PROCESSED, RAW_GROUND, RAW_GROUND_LIVE):
    _p.mkdir(parents=True, exist_ok=True)
