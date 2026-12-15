"""Download India Meteorological Department (IMD, Pune) gridded daily data and
extract the values at Bhayli. Used as the independent, official Indian
cross-check of the ERA5 weather that the model is trained on.

Products (via the `imdlib` package, from imdpune.gov.in):
  * final archive (quality controlled), completed years:
        rainfall 0.25 deg  |  max / min temperature 1.0 deg
  * real-time product, current year:
        rainfall 0.25 deg  |  max / min temperature 0.5 deg
Values at Bhayli are bilinearly interpolated from the surrounding grid cells.
IMD missing values (-999 / 99.9) are set to NaN.

Output: data/raw/weather_imd_gridded/{rain,tmax,tmin}/<year>.grd  (archive, as published)
        data/raw/weather_imd_gridded/realtime/*.grd                 (real-time, as published)
        data/raw/weather_imd_gridded/imd_daily_bhayli.csv           (date, rain_mm, tmax_c, tmin_c, source)
"""
import os, sys, json, contextlib, io, time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import imdlib as imd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C

D = C.RAW_IMD
RT = D / "realtime"; RT.mkdir(parents=True, exist_ok=True)
VARS = ["rain", "tmax", "tmin"]
COL = {"rain": "rain_mm", "tmax": "tmax_c", "tmin": "tmin_c"}


def at_bhayli(ds, var):
    da = ds[list(ds.data_vars)[0]]
    da = da.where((da > -90) & (da < 99))          # IMD fill values
    v = da.interp(lat=C.LAT, lon=C.LON, method="linear")
    s = v.to_series()
    s.index = pd.to_datetime(s.index).normalize()
    return s.rename(COL[var])


def quiet(fn, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **k)


def main():
    start = date.fromisoformat(C.START_DATE)
    yesterday = date.today() - timedelta(days=1)
    series = {v: [] for v in VARS}
    src = {}
    last_archive_year = None
    for y in range(start.year, yesterday.year + 1):
        ok = True
        for v in VARS:
            f = D / v / (f"{y}.grd" if v == "rain" else f"{y}.GRD")
            if not f.exists():
                try:
                    quiet(imd.get_data, v, y, y, fn_format="yearwise", file_dir=str(D), sub_dir=True)
                except Exception as e:
                    print(f"{v} {y}: archive not published ({str(e)[:60]})"); ok = False; continue
            series[v].append(at_bhayli(quiet(imd.open_data, v, y, y, "yearwise", str(D)).get_xarray(), v))
        if ok:
            last_archive_year = y
            src[y] = "IMD final gridded archive (rain 0.25 deg, temperature 1.0 deg)"
    rt_start = date(last_archive_year + 1, 1, 1)
    if rt_start <= yesterday:
        # The IMD server drops long requests, so fetch the real-time files month by month
        # with retries; months already parsed are cached in realtime/<var>_<YYYY-MM>.csv
        for v in VARS:
            parts = []
            for m0 in pd.date_range(rt_start, yesterday, freq="MS"):
                m1 = min((m0 + pd.offsets.MonthEnd(0)).date(), yesterday)
                cache = RT / f"{v}_{m0:%Y-%m}.csv"
                full_month = m1 == (m0 + pd.offsets.MonthEnd(0)).date()
                if cache.exists() and full_month:
                    parts.append(pd.read_csv(cache, index_col=0, parse_dates=True).iloc[:, 0]); continue
                for attempt in range(4):
                    try:
                        obj = quiet(imd.get_real_data, v, m0.date().isoformat(), m1.isoformat(), file_dir=str(RT))
                        s = at_bhayli(obj.get_xarray(), v)
                        s.to_csv(cache); parts.append(s); break
                    except Exception as e:
                        if attempt == 3:
                            print(f"{v} real-time {m0:%Y-%m}: failed ({str(e)[:80]})")
                        time.sleep(15 * (attempt + 1))
                time.sleep(3)
            if parts:
                series[v].append(pd.concat(parts))
        src[rt_start.year] = "IMD real-time gridded (rain 0.25 deg, temperature 0.5 deg)"
    df = pd.concat({v: pd.concat(series[v]) for v in VARS if series[v]}, axis=1)
    df.columns = [COL[v] for v in df.columns]
    df = df[~df.index.duplicated()].sort_index().loc[C.START_DATE:]
    df["source"] = [src.get(d.year, "") for d in df.index]
    df.index.name = "date"
    df.to_csv(D / "imd_daily_bhayli.csv")
    meta = {"provider": "India Meteorological Department, Pune (imdpune.gov.in)", "access": "imdlib " + imd.__version__,
            "point": [C.LAT, C.LON], "interpolation": "bilinear", "products": src,
            "period": [str(df.index.min().date()), str(df.index.max().date())],
            "non_missing_days": df.drop(columns="source").notna().sum().to_dict(), "downloaded_on": date.today().isoformat()}
    (D / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
