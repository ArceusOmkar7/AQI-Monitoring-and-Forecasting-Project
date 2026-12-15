"""Feature engineering for direct multi-horizon forecasting.

A forecast is issued at the END of day t (origin) for day t+h, h = 1..15.
Features are split by what is known at issue time:

  A. Autoregressive (known at t): lags/rolling stats of the target and of
     every pollutant, and recent weather (last 7 days).
  B. Calendar of the target day t+h (always known): seasonality, weekday,
     festivals.
  C. Weather of the target day t+h ("perfect-prognosis"): trained on ERA5
     actuals, supplied at inference by a numerical weather forecast
     (Open-Meteo / ECMWF-GFS 16-day forecast).
  D. Fires (known at t): ISRO Bhuvan satellite fire counts. Used only in an
     ablation experiment (they add no skill, see 05_modeling).

The target is y(t+h). No feature uses information after day t except the
calendar (B) and the weather forecast (C).
"""
import numpy as np
import pandas as pd

POLLUTANTS = ["pm2_5", "pm10", "no2", "so2", "o3_8h", "co_8h", "dust", "aerosol_optical_depth"]
WEATHER = ["temp_mean", "temp_max", "temp_min", "temp_range", "rh_mean", "dewpoint_mean",
           "precip_sum", "pressure_mean", "cloud_mean", "wind_mean", "wind_max",
           "wind_u", "wind_v", "radiation_sum"]
FUTURE_WEATHER = ["temp_mean", "temp_range", "rh_mean", "dewpoint_mean", "precip_sum",
                  "pressure_mean", "cloud_mean", "wind_mean", "wind_u", "wind_v", "radiation_sum"]
FESTIVALS = ["is_diwali", "is_holi", "is_uttarayan", "is_navratri", "diwali_window"]


def origin_features(df, target):
    """Features known at the end of day t (indexed by t)."""
    y = df[target]
    f = pd.DataFrame(index=df.index)
    for k in [0, 1, 2, 3, 4, 5, 6, 13, 20, 27]:
        f[f"y_lag{k}"] = y.shift(k)
    for w in [3, 7, 14, 30, 60]:
        f[f"y_mean{w}"] = y.rolling(w, min_periods=max(2, w // 2)).mean()
    f["y_std7"] = y.rolling(7).std()
    f["y_std30"] = y.rolling(30, min_periods=15).std()
    f["y_ewm7"] = y.ewm(span=7).mean()
    f["y_diff1"] = y.diff(1)
    f["y_diff7"] = y - y.shift(7)
    # one year ago around the same date (seasonal analogue), known at t
    f["y_lastyear_mean15"] = y.shift(365 - 7).rolling(15, min_periods=8).mean()
    for p in POLLUTANTS:
        if p == target:
            continue
        f[f"{p}_lag0"] = df[p]
        f[f"{p}_mean7"] = df[p].rolling(7, min_periods=4).mean()
    for w in WEATHER:
        f[f"wx_{w}_lag0"] = df[w]
        f[f"wx_{w}_mean7"] = df[w].rolling(7, min_periods=4).mean()
    f["wx_precip_sum30"] = df["precip_sum"].rolling(30, min_periods=15).sum()
    return f


def fire_features(df):
    f = pd.DataFrame(index=df.index)
    for c in ["fires_25km", "fires_100km"]:
        f[f"{c}_lag0"] = df[c]
        f[f"{c}_sum7"] = df[c].rolling(7, min_periods=4).sum()
    return f


def target_day_calendar(dates):
    d = pd.DatetimeIndex(dates)
    doy = d.dayofyear.values
    f = pd.DataFrame(index=d)
    f["t_doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    f["t_doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    f["t_doy2_sin"] = np.sin(4 * np.pi * doy / 365.25)
    f["t_doy2_cos"] = np.cos(4 * np.pi * doy / 365.25)
    f["t_month"] = d.month
    f["t_dow"] = d.dayofweek
    f["t_weekend"] = (d.dayofweek >= 5).astype(int)
    return f


def festival_flags(dates):
    """Festival flags for any dates (past or future) from the calendar file."""
    from common import config as C
    idx = pd.DatetimeIndex(dates)
    fest = pd.read_csv(C.RAW_CALENDAR / "festivals.csv", parse_dates=["date"])
    out = pd.DataFrame(index=idx)
    for ev in ["diwali", "holi", "uttarayan", "navratri"]:
        out[f"is_{ev}"] = idx.isin(fest.loc[fest.event == ev, "date"]).astype(int)
    out["diwali_window"] = 0
    for d in fest.loc[fest.event == "diwali", "date"]:
        out.loc[(idx >= d - pd.Timedelta(days=2)) & (idx <= d + pd.Timedelta(days=3)), "diwali_window"] = 1
    return out


def build_supervised(df, target, h, use_future_weather=True, use_fires=False, future_weather=None):
    """Return X (indexed by origin date t), y = target at t+h, and the target dates.

    future_weather: optional DataFrame of forecast weather indexed by date
    (used at inference); defaults to the observed (ERA5) weather in df."""
    X = origin_features(df, target)
    if use_fires:
        X = X.join(fire_features(df))
    tgt_dates = df.index + pd.Timedelta(days=h)
    cal = target_day_calendar(tgt_dates)
    fest = festival_flags(tgt_dates)
    fest.columns = [f"t_{c}" for c in fest.columns]
    future = cal.join(fest)
    if use_future_weather:
        src = future_weather if future_weather is not None else df
        fw = src[FUTURE_WEATHER].reindex(tgt_dates)
        fw.columns = [f"t_wx_{c}" for c in fw.columns]
        future = future.join(fw)
    future.index = df.index
    X = X.join(future)
    X["horizon"] = h
    y = df[target].shift(-h).rename("y")
    y_date = pd.Series(tgt_dates, index=df.index, name="target_date")
    return X, y, y_date
