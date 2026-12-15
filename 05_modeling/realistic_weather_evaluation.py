"""Phase 5b: how good is the model when it gets a REAL weather forecast?

train_evaluate.py feeds the target-day weather as observed (ERA5): an upper
bound ("perfect prognosis"). In deployment the model receives a numerical
weather prediction (NWP) instead. Here we re-score the saved models on the
2026 test period with:

  * NWP     : archived forecasts actually issued h days before the target day
              (Open-Meteo Previous Runs API, available for leads 1-7 days)
  * Climatol.: target-day weather replaced by its ERA5 day-of-year climatology
              (2022-2025) = a lower bound that assumes ZERO weather-forecast skill
  * Oracle  : observed ERA5 weather (upper bound, same as train_evaluate.py)

Outputs: data/raw/weather_forecast_archive/*.csv,
         05_modeling/results/realistic_weather_eval.csv, figures/*_realistic_vs_oracle.png
"""
import sys, importlib.util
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

spec = importlib.util.spec_from_file_location("bdd", C.ROOT / "02_preprocessing" / "build_daily_dataset.py")
bdd = importlib.util.module_from_spec(spec); spec.loader.exec_module(bdd)

ARCH = C.RAW / "weather_forecast_archive"; ARCH.mkdir(exist_ok=True)
RES = C.MODEL_DIR / "results"; FIG = C.MODEL_DIR / "figures"
URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
HOURLY = ["temperature_2m", "relative_humidity_2m", "dew_point_2m", "precipitation", "surface_pressure",
          "cloud_cover", "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m", "shortwave_radiation"]
MAX_LEAD = 7
TEST_START = "2026-01-01"

df = pd.read_csv(C.PROCESSED / "daily_bhayli.csv", parse_dates=["date"], index_col="date")
test_end = df.index.max().date().isoformat()


def nwp_daily(lead):
    f = ARCH / f"forecast_issued_{lead}d_before.csv"
    if not f.exists():
        js = get(URL, {"latitude": C.LAT, "longitude": C.LON, "timezone": C.TIMEZONE, "wind_speed_unit": "ms",
                       "start_date": TEST_START, "end_date": test_end,
                       "hourly": ",".join(f"{v}_previous_day{lead}" for v in HOURLY)}).json()
        h = pd.DataFrame(js["hourly"])
        h.columns = [c.replace(f"_previous_day{lead}", "") for c in h.columns]
        h.to_csv(f, index=False)
    h = pd.read_csv(f, parse_dates=["time"]).set_index("time")
    return bdd.daily_weather(h)


# ERA5 day-of-year climatology from data before the test year (no leakage)
hist = df.loc[:"2025-12-31", FUTURE_WEATHER]
clim_tbl = hist.groupby(hist.index.dayofyear).mean().rolling(15, center=True, min_periods=1).mean()
all_dates = pd.date_range(df.index.min(), df.index.max() + pd.Timedelta(days=C.HORIZON_DAYS))
clim_wx = pd.DataFrame(clim_tbl.reindex(all_dates.dayofyear).values, index=all_dates, columns=FUTURE_WEATHER)

rows, skill = [], []
for target in ["aqi", "pm2_5"]:
    for h in range(1, C.HORIZON_DAYS + 1):
        bundle = joblib.load(C.MODEL_DIR / "models" / target / f"h{h}.joblib")
        model, feats = bundle["model"], bundle["features"]
        variants = {"Oracle (observed weather)": None, "Climatological weather": clim_wx}
        if h <= MAX_LEAD:
            nwp = nwp_daily(h)
            variants["NWP forecast"] = nwp
            # forecast skill of the weather itself
            obs = df[FUTURE_WEATHER].reindex(nwp.index)
            for v in ["temp_mean", "rh_mean", "wind_mean", "precip_sum"]:
                ok = obs[v].notna() & nwp[v].notna()
                skill.append({"lead": h, "var": v, "MAE": float((obs[v][ok] - nwp[v][ok]).abs().mean()),
                              "r": float(obs[v][ok].corr(nwp[v][ok]))}) if target == "aqi" else None
        for name, wx in variants.items():
            X, y, td = build_supervised(df, target, h, use_future_weather=True, future_weather=wx)
            m = (td > "2025-12-31") & y.notna()
            Xt = X.loc[m, feats]
            ok = Xt[[c for c in feats if c.startswith("t_wx_")]].notna().all(axis=1)
            p = np.clip(model.predict(Xt[ok]), 0, None)
            yt = y[m][ok]
            rows.append({"target": target, "h": h, "weather_input": name, "n": int(ok.sum()),
                         "MAE": float(np.mean(np.abs(yt - p))), "RMSE": float(np.sqrt(np.mean((yt - p) ** 2))),
                         "R2": float(1 - np.sum((yt - p) ** 2) / np.sum((yt - yt.mean()) ** 2))})
    print(target, "done")

res = pd.DataFrame(rows)
res.round(3).to_csv(RES / "realistic_weather_eval.csv", index=False)
pd.DataFrame(skill).round(3).to_csv(RES / "nwp_weather_forecast_skill.csv", index=False)
print(res.pivot_table(index=["target", "h"], columns="weather_input", values="MAE").round(2))

base = pd.read_csv(RES / "test_metrics_by_horizon.csv")
for target in ["aqi", "pm2_5"]:
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for name, g in res[res.target == target].groupby("weather_input"):
        ax.plot(g.h, g.MAE, "o-", label=f"Model + {name}")
    for mdl, ls in [("Climatology", ":"), ("Persistence", "--")]:
        b = base[(base.target == target) & (base.model == mdl) & (base.features == "AR+calendar")]
        ax.plot(b.h, b.MAE, ls, color="grey", label=f"{mdl} baseline")
    ax.set(title=f"{target}: test-2026 MAE by weather input", xlabel="horizon (days)", ylabel="MAE")
    ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(FIG / f"{target}_realistic_vs_oracle.png", dpi=130); plt.close(fig)
