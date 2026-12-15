"""Phase 9b: do the team's extra drivers improve the stage-1 forecaster?

Tested (LightGBM, same params/split as phase 5, horizons 1/3/7/15):
  * + boundary-layer height (ERA5 BLH from the team pack) of the target day and origin
  * + slow drivers: active GujRERA projects in Bhayli (monthly), new vehicle
      registrations (monthly), Sentinel-2 NDVI (monthly)

Scored on validation (Jul-Dec 2025) and test (2026, observed weather).
Output: tables/driver_feature_tests.csv
"""
import sys, warnings
from pathlib import Path

import numpy as np
import pandas as pd
import json
from lightgbm import LGBMRegressor
from sklearn.metrics import mean_absolute_error

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.features import build_supervised

warnings.filterwarnings("ignore")
TAB = C.DRIVERS_DIR / "tables"; TAB.mkdir(exist_ok=True)
params = json.loads((C.MODEL_DIR / "results" / "run_summary.json").read_text())["lightgbm_params"]

df = pd.read_csv(C.PROCESSED / "daily_bhayli.csv", parse_dates=["date"], index_col="date")
tw = pd.read_csv(C.TEAM_RAW / "weather_era5_hourly.csv", parse_dates=["time"]).set_index("time")
blh = tw.boundary_layer_height.resample("D").agg(["mean", "max"]).reindex(pd.date_range(df.index.min(), df.index.max() + pd.Timedelta(days=20)))

act = pd.read_csv(C.DRIVERS_DIR / "tables" / "active_rera_projects_monthly.csv", index_col=0, parse_dates=True)
veh = pd.read_csv(C.TEAM_RAW / "vahan_vadodara_rto_monthly_2017_2026.csv", parse_dates=["date"])
veh = veh[veh.dimension == "category"].groupby(veh.date.dt.to_period("M")).registrations.sum()
nl = pd.read_csv(C.TEAM_RAW / "earth_engine" / "ndvi_nightlights_monthly.csv")
nl.index = pd.PeriodIndex(nl["month"], freq="M")
mon = df.index.to_period("M")
slow = pd.DataFrame({"rera_active_bhayli": act.active_bhayli_391410.reindex(mon.to_timestamp()).values,
                     "veh_regs_month": veh.reindex(mon).values,
                     "ndvi_month": nl.s2_ndvi_mean.reindex(mon).values}, index=df.index)
# monthly values are only known after the month ends -> lag by one month for leakage safety
slow = slow.shift(31)


def run(target, h, extra):
    X, y, td = build_supervised(df, target, h, use_future_weather=True)
    if "blh" in extra:
        X["t_blh_mean"] = blh["mean"].reindex(td).values
        X["t_blh_max"] = blh["max"].reindex(td).values
        X["blh_mean_lag0"] = blh["mean"].reindex(X.index).values
    if "slow" in extra:
        X = X.join(slow)
    m = X.assign(_y=y, _td=td).iloc[60:].dropna(subset=["_y"])
    m = m.dropna(subset=[c for c in m.columns if c.startswith("t_wx_")])
    X, y, td = m.drop(columns=["_y", "_td"]), m["_y"], m["_td"]
    tr, va, te = td <= C.TRAIN_END, (td > C.TRAIN_END) & (td <= C.VALID_END), td > C.VALID_END
    mk = lambda: LGBMRegressor(**params[target], subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_lambda=1.0,
                               random_state=C.SEED, verbose=-1)
    v = mean_absolute_error(y[va], mk().fit(X[tr], y[tr]).predict(X[va]))
    t = mean_absolute_error(y[te], mk().fit(X[tr | va], y[tr | va]).predict(X[te]))
    return v, t


rows = []
for target in ["aqi", "pm2_5"]:
    for h in [1, 3, 7, 15]:
        for name, extra in [("baseline (phase 5)", ()), ("+ BLH", ("blh",)), ("+ slow drivers", ("slow",)), ("+ BLH + slow", ("blh", "slow"))]:
            v, t = run(target, h, extra)
            rows.append({"target": target, "h": h, "features": name, "val_MAE": v, "test_MAE": t})
        print(target, h, "done")
res = pd.DataFrame(rows)
res.round(3).to_csv(TAB / "driver_feature_tests.csv", index=False)
summ = res.groupby(["target", "features"])[["val_MAE", "test_MAE"]].mean().round(3)
summ.to_csv(TAB / "driver_feature_tests_summary.csv")
print(summ)
