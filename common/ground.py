"""Ground (CPCB Bapunagar CAAQMS) data: hourly -> CPCB daily averages -> AQI.

Unit handling (verified in 07_ground_truth_validation):
OpenAQ labels CPCB gas values as "ppb" until 7 Dec 2026, but the numbers are
CPCB's native units (ug/m3 for NO2/SO2/NO, mg/m3 for CO). After 7 Dec they are
labelled ug/m3 (CO in ug/m3). Both are spliced into one native-unit series:
  * gases labelled ppb      -> used as-is (native)
  * CO labelled ug/m3       -> divided by 1000 (mg/m3)
"""
import numpy as np
import pandas as pd

from common import config as C
from common.aqi import aqi_from_daily

MIN_HOURS_24H = 16  # CPCB AQI rule: >= 16 hourly values for a 24-h average


def load_hourly():
    h = pd.read_csv(C.RAW_GROUND / "bapunagar_hourly.csv", parse_dates=["hour"]).set_index("hour")
    out = pd.DataFrame(index=h.index)
    for col in h.columns:
        param, unit = col.split("|", 1)
        v = h[col].astype(float)
        if param == "co" and unit != "ppb":
            v = v / 1000.0  # ug/m3 -> mg/m3
        out[param] = out[param].combine_first(v) if param in out else v
    return out.rename(columns={"pm25": "pm2_5"})


def daily(h):
    day = h.index.floor("D")
    d = pd.DataFrame()
    for p in ["pm10", "pm2_5", "no2", "so2", "no", "relativehumidity", "temperature", "wind_speed"]:
        if p in h:
            g = h[p].groupby(day)
            d[p] = g.mean().where(g.count() >= MIN_HOURS_24H)
    for p, name in [("o3", "o3_8h"), ("co", "co_8h")]:
        r8 = h[p].rolling(8, min_periods=6).mean()
        d[name] = r8.groupby(day).max().where(h[p].groupby(day).count() >= MIN_HOURS_24H)
    d.index.name = "date"
    a = aqi_from_daily(d)
    return d.join(a)


def load_daily():
    return daily(load_hourly())


LIVE_POLLUTANTS = {"PM10": "pm10", "PM2.5": "pm2_5", "NO2": "no2", "SO2": "so2", "CO": "co", "OZONE": "o3", "NH3": "nh3"}


def load_live_daily(station="Bapunagar"):
    """Daily ground AQI from logged CPCB real-time snapshots (data.gov.in).

    Each snapshot carries 24-h average sub-indices ending at `last_update`.
    It is assigned to the calendar day of the window's midpoint
    (last_update - 12 h); when several snapshots map to one day the latest
    is kept. AQI = max sub-index (>= 3 pollutants incl. PM10 or PM2.5, CPCB rule).
    PM2.5 concentration is recovered by inverting the CPCB sub-index.
    """
    from common.aqi import concentration_from_subindex
    f = C.RAW_GROUND_LIVE / "vadodara_snapshots.csv"
    if not f.exists():
        return pd.DataFrame(columns=["aqi", "pm2_5"])
    s = pd.read_csv(f)
    s = s[s.station.str.contains(station, case=False, na=False)]
    s["last_update"] = pd.to_datetime(s.last_update, format="%d-%m-%Y %H:%M:%S")
    s["subindex_avg"] = pd.to_numeric(s.subindex_avg, errors="coerce")
    w = s.pivot_table(index="last_update", columns="pollutant_id", values="subindex_avg", aggfunc="last")
    used = [c for c in w.columns if c in ("PM10", "PM2.5", "NO2", "SO2", "CO", "OZONE", "NH3")]
    n = w[used].notna().sum(axis=1)
    has_pm = w[[c for c in ("PM10", "PM2.5") if c in w]].notna().any(axis=1)
    out = pd.DataFrame(index=w.index)
    out["aqi"] = w[used].max(axis=1).where((n >= 3) & has_pm)
    out["pm2_5"] = concentration_from_subindex(w["PM2.5"], "pm2_5") if "PM2.5" in w else np.nan
    out["date"] = (out.index - pd.Timedelta(hours=12)).normalize()
    out = out.sort_index().groupby("date").last()
    out.index.name = "date"
    return out


def combined_daily():
    """OpenAQ archive (complete days) + live snapshots for days the archive does not have yet."""
    arch = load_daily()[["aqi", "pm2_5"]]
    live = load_live_daily()
    live = live[~live.index.isin(arch.dropna(subset=["aqi"]).index)]
    out = pd.concat([arch, live[["aqi", "pm2_5"]]]).sort_index()
    out["source"] = ["live" if d in live.index else "archive" for d in out.index]
    return out[~out.index.duplicated(keep="first")]


def load_bulletin(city="Vadodara"):
    b = pd.read_csv(C.TEAM_RAW / "cpcb_daily_bulletin_gujarat_nearby.csv", parse_dates=["date"])
    return b[b.city == city].set_index("date")[["aqi", "prominent_pollutant", "aqi_category"]]
