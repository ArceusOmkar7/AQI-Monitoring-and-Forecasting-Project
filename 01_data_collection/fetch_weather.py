"""Download historical hourly weather for Bhayli: ERA5 reanalysis (ECMWF /
Copernicus Climate Change Service) via the Open-Meteo Historical Weather API.
These are the model's weather features.

The independent cross-check of this weather uses the official Indian source,
IMD gridded data: see fetch_imd_gridded.py.

Output: data/raw/weather_era5/era5_hourly_<year>.csv
"""
import sys, json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.http import get

ERA5_URL = "https://archive-api.open-meteo.com/v1/archive"
HOURLY = [
    "temperature_2m", "relative_humidity_2m", "dew_point_2m", "precipitation",
    "surface_pressure", "cloud_cover", "wind_speed_10m", "wind_direction_10m",
    "wind_gusts_10m", "shortwave_radiation",
]
def fetch_era5(end):
    start = date.fromisoformat(C.START_DATE)
    for year in range(start.year, end.year + 1):
        s, e = max(start, date(year, 1, 1)), min(end, date(year, 12, 31))
        js = get(ERA5_URL, {
            "latitude": C.LAT, "longitude": C.LON, "hourly": ",".join(HOURLY),
            "start_date": s.isoformat(), "end_date": e.isoformat(),
            "timezone": C.TIMEZONE, "wind_speed_unit": "ms",
        }).json()
        df = pd.DataFrame(js["hourly"])
        df.to_csv(C.RAW_WEATHER / f"era5_hourly_{year}.csv", index=False)
        print(f"ERA5 {year}: {len(df)} rows, last non-null temp at "
              f"{df.loc[df.temperature_2m.notna(), 'time'].max()}")
    meta = {"source": "ERA5 / ERA5-Land reanalysis (ECMWF, Copernicus C3S) via Open-Meteo "
                      "Historical Weather API", "url": ERA5_URL, "units": js["hourly_units"],
            "grid_point": [js["latitude"], js["longitude"]], "downloaded_on": date.today().isoformat()}
    (C.RAW_WEATHER / "metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    fetch_era5(date.today() - timedelta(days=1))
