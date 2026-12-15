"""Phase 6: issue the live 15-day AQI and PM2.5 forecast for Bhayli.

Steps
 1. (optional --refresh) re-download recent CAMS + ERA5 data, the CPCB ground
    archive (OpenAQ) and a CPCB real-time snapshot (data.gov.in), and rebuild
    the daily table so the forecast starts from the latest observed day.
 2. Download the 16-day weather forecast (Open-Meteo, ECMWF/GFS blend) and
    aggregate it to daily values exactly like the training weather.
 3. Stage 1: build features with origin = last observed day; run the 15
    per-horizon LightGBM models (CAMS scale).
 4. Stage 2: calibrate to the CPCB ground scale (MOS). Uses the 0-day-latency
    model when a live CPCB value exists for the origin, otherwise the 4-day
    archive model; 80 % intervals from cross-validation residuals.
 5. Also fetch CAMS' own 4-day chemical forecast for comparison.

Run:  python 06_forecast/forecast_next_15_days.py [--refresh]
Output: 06_forecast/outputs/forecast_<origin>.csv/.png and latest_forecast.csv
"""
import sys, subprocess, importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.http import get
from common.features import build_supervised, FUTURE_WEATHER
from common.aqi import aqi_category, aqi_from_daily, sub_index
from common.ground import combined_daily as load_ground_combined

OUT = C.FORECAST_DIR / "outputs"; OUT.mkdir(exist_ok=True)
spec = importlib.util.spec_from_file_location("bdd", C.ROOT / "02_preprocessing" / "build_daily_dataset.py")
bdd = importlib.util.module_from_spec(spec); spec.loader.exec_module(bdd)
HOURLY = ["temperature_2m", "relative_humidity_2m", "dew_point_2m", "precipitation", "surface_pressure",
          "cloud_cover", "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m", "shortwave_radiation"]
VALIDATED_LEAD = 7  # leads verified against archived real forecasts (see 05_modeling)

if "--refresh" in sys.argv:
    for s in ["01_data_collection/fetch_air_quality.py", "01_data_collection/fetch_weather.py",
              "01_data_collection/fetch_ground_openaq.py", "01_data_collection/fetch_ground_live_cpcb.py",
              "02_preprocessing/build_daily_dataset.py"]:
        subprocess.run([sys.executable, str(C.ROOT / s)], check=True)

df = pd.read_csv(C.PROCESSED / "daily_bhayli.csv", parse_dates=["date"], index_col="date")
origin = df.index.max()

# ---------------------------------------------------------------- 1. weather forecast
js = get("https://api.open-meteo.com/v1/forecast", {
    "latitude": C.LAT, "longitude": C.LON, "hourly": ",".join(HOURLY), "timezone": C.TIMEZONE,
    "wind_speed_unit": "ms", "past_days": 3, "forecast_days": 16}).json()
hf = pd.DataFrame(js["hourly"]); hf["time"] = pd.to_datetime(hf["time"])
hf.to_csv(C.RAW_FORECAST / f"weather_forecast_issued_{pd.Timestamp.today().date()}.csv", index=False)
nwp = bdd.daily_weather(hf.set_index("time"))

# fall back to climatology for any target day the NWP does not cover
hist = df[FUTURE_WEATHER]
clim_tbl = hist.groupby(hist.index.dayofyear).mean().rolling(15, center=True, min_periods=1).mean()
dates = pd.date_range(df.index.min(), origin + pd.Timedelta(days=C.HORIZON_DAYS))
wx = pd.DataFrame(clim_tbl.reindex(dates.dayofyear).values, index=dates, columns=FUTURE_WEATHER)
wx.loc[df.index, FUTURE_WEATHER] = df[FUTURE_WEATHER]           # observed past
nwp = nwp[nwp.index > origin]
wx.loc[nwp.index.intersection(wx.index), FUTURE_WEATHER] = nwp[FUTURE_WEATHER]
wx_source = {d: ("NWP" if d in nwp.index else "climatology") for d in wx.index if d > origin}

# ---------------------------------------------------------------- 2. model inference
rows = []
for h in range(1, C.HORIZON_DAYS + 1):
    tdate = origin + pd.Timedelta(days=h)
    row = {"date": tdate.date(), "horizon_days": h, "weather_input": wx_source[tdate],
           "confidence": "validated (NWP lead <= 7 d)" if h <= VALIDATED_LEAD else "seasonal guidance (lead > 7 d)"}
    for target in ["aqi", "pm2_5"]:
        b = joblib.load(C.MODEL_DIR / "models" / target / f"h{h}.joblib")
        X, _, _ = build_supervised(df, target, h, use_future_weather=True, future_weather=wx)
        p = float(np.clip(b["model"].predict(X.loc[[origin], b["features"]])[0], 0, None))
        lo, hi = max(0.0, p + b["residual_q10"]), p + b["residual_q90"]
        row[f"s1_{target}"], row[f"s1_{target}_low80"], row[f"s1_{target}_high80"] = round(p, 1), round(lo, 1), round(hi, 1)
        row[f"_s1_raw_{target}"] = p
    for c in ["temp_mean", "rh_mean", "wind_mean", "precip_sum"]:
        row[f"wx_{c}"] = round(float(wx.at[tdate, c]), 1)
    rows.append(row)
fc = pd.DataFrame(rows)

# ---------------------------------------------------------------- 2b. stage 2: calibrate to ground (CPCB Bapunagar)
# Ground series = OpenAQ archive (complete days, ~4-day delay) + CPCB real-time feed
# snapshots (data.gov.in) for the most recent days. If a live value exists for the
# origin day (or the day after it, i.e. already observed when the forecast is issued),
# the 0-day-latency calibration is used; otherwise the 4-day archive calibration.
ground = load_ground_combined()
g_full = ground.reindex(pd.date_range(ground.index.min() - pd.Timedelta(days=40), origin + pd.Timedelta(days=1)))
live_val = g_full.aqi.get(origin, np.nan)
if np.isnan(live_val):
    live_val = g_full.aqi.get(origin + pd.Timedelta(days=1), np.nan)
    if not np.isnan(live_val):  # most recent observation stands in for the origin day
        g_full.loc[origin, ["aqi", "pm2_5"]] = g_full.loc[origin + pd.Timedelta(days=1), ["aqi", "pm2_5"]].values
L = 0 if not np.isnan(live_val) else C.GROUND_LATENCY_DAYS
g_full = g_full.loc[:origin]
lagged = g_full.shift(L)
gfeat = {"g_aqi_lag": lagged.aqi.get(origin, np.nan),
         "g_aqi_mean7": lagged.aqi.rolling(7, min_periods=3).mean().get(origin, np.nan),
         "g_pm25_lag": lagged.pm2_5.get(origin, np.nan)}
ground_ok = not np.isnan(gfeat["g_aqi_mean7"])
last_ground = ground.aqi.last_valid_index()
for target in ["aqi", "pm2_5"]:
    mos = joblib.load(C.CALIB_DIR / "models" / f"mos_{target}_latency_{L}d.joblib")
    model, feats, rq = ((mos["model"], mos["features"], mos["residual_q"]) if ground_ok else
                        (mos["fallback_model"], mos["fallback_features"], mos["fallback_residual_q"]))
    X2 = pd.DataFrame([{f"s1_{t}": r[f"_s1_raw_{t}"] for t in ["aqi", "pm2_5"]} | gfeat for r in rows])
    p2 = np.clip(model.predict(X2[feats]), 0, None)
    fc[f"{target}_forecast"] = p2.round(1)
    fc[f"{target}_low80"] = [round(max(0.0, v + rq[h][0]), 1) for v, h in zip(p2, fc.horizon_days)]
    fc[f"{target}_high80"] = [round(v + rq[h][1], 1) for v, h in zip(p2, fc.horizon_days)]
src_last = ground.source.get(last_ground, "archive")
fc["aqi_category"] = aqi_category(fc["aqi_forecast"]).values
fc["pm2_5_category"] = aqi_category(pd.Series(sub_index(fc["pm2_5_forecast"], "pm2_5"))).values
fc["calibration"] = (f"MOS, ground latency {L} d, CPCB data up to {last_ground.date()} ({src_last})" if ground_ok
                     else "MOS fallback (no recent ground data)")
fc = fc.drop(columns=[c for c in fc.columns if c.startswith("_s1_raw_")])
lead = ["date", "horizon_days", "aqi_forecast", "aqi_low80", "aqi_high80", "aqi_category",
        "pm2_5_forecast", "pm2_5_low80", "pm2_5_high80", "pm2_5_category", "confidence", "calibration", "weather_input"]
fc = fc[lead + [c for c in fc.columns if c not in lead]]

# ---------------------------------------------------------------- 3. CAMS chemical forecast (comparison)
try:
    aq = get("https://air-quality-api.open-meteo.com/v1/air-quality", {
        "latitude": C.LAT, "longitude": C.LON, "timezone": C.TIMEZONE, "domains": "cams_global", "past_days": 1,
        "forecast_days": 5, "hourly": "pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone,dust,aerosol_optical_depth"}).json()
    ah = pd.DataFrame(aq["hourly"]); ah["time"] = pd.to_datetime(ah["time"])
    cams = aqi_from_daily(bdd.daily_pollutants(ah.set_index("time")))
    fc["cams_own_forecast_aqi_uncalibrated"] = fc["date"].map({d.date(): v for d, v in cams["aqi"].items()})
except Exception as e:  # comparison only; never block the forecast
    print("CAMS comparison unavailable:", e)

name = f"forecast_{origin.date()}"
fc.to_csv(OUT / f"{name}.csv", index=False)
fc.to_csv(OUT / "latest_forecast.csv", index=False)
print(f"Origin (last observed day): {origin.date()}")
print("Ground-calibrated:", fc.calibration.iloc[0])
print(fc[["date", "horizon_days", "aqi_forecast", "aqi_low80", "aqi_high80", "aqi_category", "pm2_5_forecast",
          "pm2_5_category", "s1_aqi", "confidence"]].to_string(index=False))

# ---------------------------------------------------------------- 4. figure
gh = ground.aqi.loc[origin - pd.Timedelta(days=60):]
fig, ax = plt.subplots(figsize=(13, 5))
for a, b_, col in [(0, 50, "#009865"), (50, 100, "#a3c853"), (100, 200, "#fff833"), (200, 300, "#f29c33"), (300, 400, "#e93f33")]:
    ax.axhspan(a, b_, color=col, alpha=0.15)
ax.plot(gh.index, gh.values, "k.-", label="observed ground AQI, CPCB Bapunagar (archive + live feed, last 60 days)")
d = pd.to_datetime(fc.date)
ax.fill_between(d, fc.aqi_low80, fc.aqi_high80, color="#2ca02c", alpha=0.25, label="80% interval")
ax.plot(d, fc.aqi_forecast, "o-", color="#2ca02c", label="15-day forecast (ground-calibrated)")
ax.plot(d, fc.s1_aqi, ":", color="#7f7f7f", label="stage-1 CAMS-scale forecast (uncalibrated)")
ax.axvline(origin + pd.Timedelta(days=VALIDATED_LEAD) + pd.Timedelta(hours=12), color="grey", ls=":", label="end of validated weather lead (7 d)")
ax.set(title=f"AQI forecast for Vadodara / Bhayli issued {origin.date()} (calibrated to CPCB ground data)", ylabel="AQI (CPCB NAQI)", ylim=(0, 320))
ax.legend(fontsize=8, loc="upper left"); fig.tight_layout(); fig.savefig(OUT / f"{name}.png", dpi=130); plt.close(fig)
