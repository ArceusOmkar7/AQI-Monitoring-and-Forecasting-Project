"""Phase 2: turn raw hourly/point data into one clean DAILY table for Bhayli.

Steps
 1. CAMS hourly pollutants -> CPCB averaging (24-h mean / max 8-h mean),
    75 % completeness rule (>= 18 valid hours/day).
 2. Compute CPCB NAQI (AQI), prominent pollutant and category.
 3. ERA5 hourly weather -> daily aggregates (mean/max/min/sum, vector wind).
 4. ISRO Bhuvan (NRSC) active-fire detections -> daily fire counts within 25 km / 100 km.
 5. Festival flags.
 6. Quality report (missing values, gaps) -> 02_preprocessing/quality_report.json

Output: data/processed/daily_bhayli.csv
"""
import sys, json, glob
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.aqi import aqi_from_daily

MIN_HOURS = 18  # CPCB: 75 % of 24 hourly values needed for a valid daily mean


def load_hourly(folder, pattern):
    files = sorted(glob.glob(str(folder / pattern)))
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    df["time"] = pd.to_datetime(df["time"])
    return df.drop_duplicates("time").set_index("time").sort_index()


def daily_pollutants(h):
    h = h.rename(columns={"nitrogen_dioxide": "no2", "sulphur_dioxide": "so2",
                          "ozone": "o3", "carbon_monoxide": "co"})
    h["co"] = h["co"] / 1000.0  # ug/m3 -> mg/m3 (CPCB unit for CO)
    day = h.index.floor("D")
    out = pd.DataFrame()
    for col in ["pm10", "pm2_5", "no2", "so2", "dust", "aerosol_optical_depth"]:
        g = h[col].groupby(day)
        out[col] = g.mean().where(g.count() >= MIN_HOURS)
    for col in ["o3", "co"]:
        r8 = h[col].rolling(8, min_periods=6).mean()
        g = r8.groupby(day)
        out[f"{col}_8h"] = g.max().where(h[col].groupby(day).count() >= MIN_HOURS)
    out.index.name = "date"
    return out


def daily_weather(h):
    day = h.index.floor("D")
    g = h.groupby(day)
    w = pd.DataFrame({
        "temp_mean": g.temperature_2m.mean(),
        "temp_max": g.temperature_2m.max(),
        "temp_min": g.temperature_2m.min(),
        "rh_mean": g.relative_humidity_2m.mean(),
        "dewpoint_mean": g.dew_point_2m.mean(),
        "precip_sum": g.precipitation.sum(min_count=MIN_HOURS),
        "pressure_mean": g.surface_pressure.mean(),
        "cloud_mean": g.cloud_cover.mean(),
        "wind_mean": g.wind_speed_10m.mean(),
        "wind_max": g.wind_speed_10m.max(),
        "gust_max": g.wind_gusts_10m.max(),
        "radiation_sum": g.shortwave_radiation.sum(min_count=MIN_HOURS) * 3600 / 1e6,  # MJ/m2
    })
    # Vector-average wind direction: average u/v components, not angles.
    rad = np.deg2rad(h.wind_direction_10m)
    u = (-h.wind_speed_10m * np.sin(rad)).groupby(day).mean()
    v = (-h.wind_speed_10m * np.cos(rad)).groupby(day).mean()
    w["wind_u"], w["wind_v"] = u, v
    w["wind_dir"] = (np.rad2deg(np.arctan2(-u, -v)) + 360) % 360
    w["temp_range"] = w.temp_max - w.temp_min  # proxy for stability/inversions
    valid = h.temperature_2m.groupby(day).count() >= MIN_HOURS
    w = w[valid]
    w.index.name = "date"
    return w


def daily_fires(index):
    """Daily counts of ISRO Bhuvan (NRSC) JPSS-1 VIIRS 375 m fire detections near Bhayli.
    Days on which Bhuvan has no data for India are NaN (unknown), not 0."""
    pts, cov = C.RAW_FIRES / "bhuvan_fires_bhayli100km.csv", C.RAW_FIRES / "bhuvan_daily_coverage.csv"
    if not cov.exists():
        return pd.DataFrame(index=index), None
    fr = pd.read_csv(pts, parse_dates=["date"]) if pts.exists() else pd.DataFrame(columns=["date", "dist_km"])
    cv = pd.read_csv(cov, parse_dates=["date"]).set_index("date")
    have = cv.index[cv.india_detections_375m > 0]
    out = pd.DataFrame(index=index)
    for r in C.FIRE_RADII_KM:
        cnt = fr[fr.dist_km <= r].groupby("date").size()
        out[f"fires_{r}km"] = cnt.reindex(index, fill_value=0)
    out.loc[~out.index.isin(have)] = np.nan  # no Bhuvan data that day -> unknown, not zero
    return out, (have.min(), have.max()) if len(have) else None


def festival_flags(index):
    fest = pd.read_csv(C.RAW_CALENDAR / "festivals.csv", parse_dates=["date"])
    out = pd.DataFrame(index=index)
    for ev in ["diwali", "holi", "uttarayan", "navratri"]:
        out[f"is_{ev}"] = index.isin(fest.loc[fest.event == ev, "date"]).astype(int)
    # Diwali effect lasts a few days around the night of fireworks
    dw = fest.loc[fest.event == "diwali", "date"]
    out["diwali_window"] = 0
    for d in dw:
        out.loc[(index >= d - pd.Timedelta(days=2)) & (index <= d + pd.Timedelta(days=3)), "diwali_window"] = 1
    return out


def main():
    aq_h = load_hourly(C.RAW_AQ, "cams_hourly_*.csv")
    wx_h = load_hourly(C.RAW_WEATHER, "era5_hourly_*.csv")

    pol = daily_pollutants(aq_h)
    aqi = aqi_from_daily(pol)
    wx = daily_weather(wx_h)

    idx = pd.date_range(C.START_DATE, max(pol.index.max(), wx.index.max()), freq="D", name="date")
    df = pol.reindex(idx).join(aqi.reindex(idx)).join(wx.reindex(idx))
    fires, fires_until = daily_fires(idx)
    df = df.join(fires).join(festival_flags(idx))

    # Trim trailing days where the target is missing.
    df = df.loc[: df.aqi.last_valid_index()]
    df.to_csv(C.PROCESSED / "daily_bhayli.csv")

    report = {
        "rows": len(df), "start": str(df.index.min().date()), "end": str(df.index.max().date()),
        "missing_per_column": {k: int(v) for k, v in df.isna().sum().items() if v},
        "aqi_missing_days": [str(d.date()) for d in df.index[df.aqi.isna()]],
        "fires_coverage": [str(fires_until[0].date()), str(fires_until[1].date())] if fires_until else None,
        "fire_days_missing_in_period": int(df.fires_100km.isna().sum()) if "fires_100km" in df else None,
        "hourly_aq_rows": len(aq_h), "hourly_weather_rows": len(wx_h),
    }
    (Path(__file__).parent / "quality_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "aqi_missing_days"}, indent=2))
    print("AQI missing days:", len(report["aqi_missing_days"]))
    print(df[["pm2_5", "pm10", "no2", "so2", "o3_8h", "co_8h", "aqi"]].describe().round(1))


if __name__ == "__main__":
    main()
