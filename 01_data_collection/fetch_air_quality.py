"""Download hourly pollutant concentrations for Bhayli from CAMS (Copernicus
Atmosphere Monitoring Service) via the Open-Meteo Air Quality API.

Output: data/raw/air_quality_cams/cams_hourly_<year>.csv  (one file per year)
        data/raw/air_quality_cams/metadata.json
"""
import sys, json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.http import get

URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
VARS = [
    "pm10", "pm2_5", "carbon_monoxide", "nitrogen_dioxide", "sulphur_dioxide",
    "ozone", "dust", "aerosol_optical_depth",
]


def main():
    end = date.today() - timedelta(days=1)
    start = date.fromisoformat(C.START_DATE)
    meta = None
    for year in range(start.year, end.year + 1):
        s = max(start, date(year, 1, 1))
        e = min(end, date(year, 12, 31))
        params = {
            "latitude": C.LAT, "longitude": C.LON, "hourly": ",".join(VARS),
            "start_date": s.isoformat(), "end_date": e.isoformat(),
            "timezone": C.TIMEZONE, "domains": "cams_global",
        }
        js = get(URL, params).json()
        df = pd.DataFrame(js["hourly"])
        out = C.RAW_AQ / f"cams_hourly_{year}.csv"
        df.to_csv(out, index=False)
        print(f"{year}: {len(df):5d} hourly rows -> {out.name}")
        meta = {k: js[k] for k in ("latitude", "longitude", "elevation", "timezone")}
        meta["units"] = js["hourly_units"]

    meta.update({
        "source": "CAMS global atmospheric composition forecasts/analysis (ECMWF, Copernicus) "
                  "served by Open-Meteo Air Quality API",
        "url": URL, "requested_point": [C.LAT, C.LON], "site": C.SITE_NAME,
        "grid_resolution": "~0.4 deg (~45 km)", "downloaded_on": date.today().isoformat(),
        "period": [C.START_DATE, end.isoformat()],
    })
    (C.RAW_AQ / "metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
