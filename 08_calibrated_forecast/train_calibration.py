"""Phase 8: calibrate the 15-day forecast to ground truth (CPCB Bapunagar).

Approach: Model Output Statistics (MOS), the standard way operational
forecasting centres correct a model's systematic errors with observations.

  Stage 1 (phase 5): CAMS-based LightGBM forecasts AQI / PM2.5 for day t+h.
  Stage 2 (here)   : MOS model maps [stage-1 forecast, latest ground
                     observations, target-day weather, season] -> ground value.

Ground observations reach the public OpenAQ archive ~4 days late, so ground
features are taken at t-4 (never at t). Stage-1 forecasts for 2026 are fully
out-of-sample (stage-1 models were trained only on data up to 2025-12-31).

Validation (only ~10 months of ground data exist):
  * LOMO : leave-one-month-out cross-validation (each month predicted by a
           model trained on the other months)
  * FWD  : forward-chaining (train on months before m, predict month m),
           strict "no future data" test, months May-Dec
  * NWP  : the LOMO models re-scored with stage-1 forecasts and weather from
           REAL archived weather forecasts (leads 1-7 days)

Run:     python 08_calibrated_forecast/train_calibration.py --latency 4   (archive only)
         python 08_calibrated_forecast/train_calibration.py --latency 0   (with CPCB live feed)
Outputs: results/latency_<L>d/, figures/latency_<L>d/, models/mos_<target>_latency_<L>d.joblib,
         data/processed/mos_training_rows_<target>_latency_<L>d.csv
"""
import sys, json, importlib.util, warnings
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from lightgbm import LGBMRegressor

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.features import build_supervised, FUTURE_WEATHER
from common.metrics import metrics, categorize
from common.aqi import CATEGORY_ORDER
from common.ground import load_daily

warnings.filterwarnings("ignore")
# Ground-data delay (days before the origin) the model is trained for:
#   --latency 4 : OpenAQ public archive only (default, always available)
#   --latency 0 : CPCB real-time feed (data.gov.in) logged daily -> ground value of the origin day
L = int(sys.argv[sys.argv.index("--latency") + 1]) if "--latency" in sys.argv else C.GROUND_LATENCY_DAYS
TAG = f"latency_{L}d"
RES = C.CALIB_DIR / "results" / TAG; RES.mkdir(parents=True, exist_ok=True)
FIG = C.CALIB_DIR / "figures" / TAG; FIG.mkdir(parents=True, exist_ok=True)
MOD = C.CALIB_DIR / "models"; MOD.mkdir(exist_ok=True)
print(f"=== ground latency: {L} days ===")
H = range(1, C.HORIZON_DAYS + 1)
GROUND_TARGET = {"aqi": "aqi", "pm2_5": "pm2_5"}

spec = importlib.util.spec_from_file_location("bdd", C.ROOT / "02_preprocessing" / "build_daily_dataset.py")
bdd = importlib.util.module_from_spec(spec); spec.loader.exec_module(bdd)

cams = pd.read_csv(C.PROCESSED / "daily_bhayli.csv", parse_dates=["date"], index_col="date")
ground = load_daily()
team_wx = pd.read_csv(C.TEAM_RAW / "weather_era5_hourly.csv", parse_dates=["time"]).set_index("time")
blh = team_wx.boundary_layer_height.resample("D").mean()  # ERA5 BLH (team pack, city centre) - ablation only


def ground_features(origins):
    """Ground information available at origin t (values at t-L and the 7 days before)."""
    g = ground.reindex(pd.date_range(ground.index.min() - pd.Timedelta(days=40), ground.index.max()))
    out = pd.DataFrame(index=origins)
    lagged = g.shift(L)
    out["g_aqi_lag"] = lagged.aqi.reindex(origins).values
    out["g_aqi_mean7"] = lagged.aqi.rolling(7, min_periods=3).mean().reindex(origins).values
    out["g_pm10_lag"] = lagged.pm10.reindex(origins).values
    out["g_pm25_lag"] = lagged.pm2_5.reindex(origins).values
    out["g_co_lag"] = lagged.co_8h.reindex(origins).values
    return out


def stage1_forecasts(h, weather=None):
    """Out-of-sample stage-1 forecasts (AQI + PM2.5) for every origin, given a weather source."""
    out = {}
    for tgt in ["aqi", "pm2_5"]:
        b = joblib.load(C.MODEL_DIR / "models" / tgt / f"h{h}.joblib")
        X, _, td = build_supervised(cams, tgt, h, use_future_weather=True, future_weather=weather)
        X = X[b["features"]]
        ok = X[[c for c in b["features"] if c.startswith("t_wx_")]].notna().all(axis=1) & (td > "2025-12-31")
        out[f"s1_{tgt}"] = pd.Series(np.clip(b["model"].predict(X[ok]), 0, None), index=X.index[ok])
        out["target_date"] = td
    return pd.DataFrame(out).dropna(subset=["s1_aqi"])


def rows_for(h, weather=None):
    s1 = stage1_forecasts(h, weather)
    d = s1.target_date
    wx_src = weather if weather is not None else cams
    wx = wx_src[["temp_mean", "temp_range", "rh_mean", "precip_sum", "wind_mean", "wind_u", "wind_v"]].reindex(d)
    wx.columns = [f"t_wx_{c}" for c in wx.columns]; wx.index = s1.index
    r = s1.join(wx).join(ground_features(s1.index))
    r["cams_aqi_at_origin"] = cams.aqi.reindex(s1.index).values
    doy = pd.DatetimeIndex(d).dayofyear.values
    r["t_doy_sin"], r["t_doy_cos"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
    r["t_blh"] = blh.reindex(d).values
    r["h"] = h
    for t in GROUND_TARGET:
        r[f"y_{t}"] = ground[GROUND_TARGET[t]].reindex(d).values
    return r


FEATS_FULL = ["s1_aqi", "s1_pm2_5", "cams_aqi_at_origin", "g_aqi_lag", "g_aqi_mean7", "g_pm10_lag", "g_pm25_lag", "g_co_lag",
              "t_wx_temp_mean", "t_wx_temp_range", "t_wx_rh_mean", "t_wx_precip_sum", "t_wx_wind_mean", "t_wx_wind_u", "t_wx_wind_v",
              "t_doy_sin", "t_doy_cos", "h"]
FEATS_NOGROUND = [f for f in FEATS_FULL if not f.startswith("g_")]


def ridge():
    return make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(), Ridge(alpha=30.0))


def lgbm():
    return LGBMRegressor(n_estimators=400, learning_rate=0.03, num_leaves=7, min_child_samples=25, subsample=0.8,
                         subsample_freq=1, colsample_bytree=0.8, reg_lambda=5.0, random_state=C.SEED, verbose=-1)


def linear():
    return make_pipeline(SimpleImputer(strategy="median"), Ridge(alpha=1e-6))


def compact_ridge():
    return make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(), Ridge(alpha=10.0))


def candidates(tgt):
    s1 = f"s1_{tgt}"
    glag = "g_aqi_lag" if tgt == "aqi" else "g_pm25_lag"
    return {
        "Linear bias correction of stage-1": (linear, [s1]),
        "Compact Ridge (stage-1 + recent ground)": (compact_ridge, [s1, glag, "g_aqi_mean7"]),
        "Ridge-MOS (stage-1 + ground + weather)": (ridge, FEATS_FULL),
        "LightGBM-MOS (stage-1 + ground + weather)": (lgbm, FEATS_FULL),
        "Ridge-MOS without live ground data": (ridge, FEATS_NOGROUND),
        "Ridge-MOS + BLH (ablation)": (ridge, FEATS_FULL + ["t_blh"]),
    }


def predict_baselines(tr, te, tgt):
    s1col = f"s1_{tgt}"
    pers = te[f"g_{'aqi' if tgt == 'aqi' else 'pm25'}_lag"].fillna(tr[f"y_{tgt}"].mean())
    return {"Raw stage-1 forecast (uncalibrated)": te[s1col].values,
            "Ground persistence (value at t-4)": pers.values,
            "Ground mean of training months": np.full(len(te), tr[f"y_{tgt}"].mean())}


def run_cv(R, tgt, scheme):
    R = R.dropna(subset=[f"y_{tgt}"]).copy()
    month = R.target_date.dt.to_period("M").astype(str).replace({"2026-01": "2026-02"})
    R["fold"] = month.values
    preds = []
    folds = sorted(R.fold.unique())
    for m in folds:
        te = R.fold == m
        tr = (R.fold != m) if scheme == "LOMO" else (R.fold < m)
        if scheme == "FWD" and (m < "2026-05"):
            continue
        Tr, Te = R[tr], R[te]
        out = predict_baselines(Tr, Te, tgt)
        for name, (mk, feats) in candidates(tgt).items():
            out[name] = mk().fit(Tr[feats], Tr[f"y_{tgt}"]).predict(Te[feats])
        for name, p in out.items():
            preds.append(pd.DataFrame({"model": name, "fold": m, "h": Te.h.values, "origin": Te.index,
                                       "target_date": Te.target_date.values, "actual": Te[f"y_{tgt}"].values,
                                       "pred": np.clip(p, 0, None)}))
    return pd.concat(preds, ignore_index=True)


def score(P, tgt, by_h=False):
    keys = ["model", "h"] if by_h else ["model"]
    rows = [{**dict(zip(keys, k if isinstance(k, tuple) else (k,))), **metrics(g.actual, g.pred, tgt)}
            for k, g in P.groupby(keys)]
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- build rows
print("building rows ...")
R_oracle = pd.concat([rows_for(h) for h in H])
for tgt in GROUND_TARGET:
    R_oracle.dropna(subset=[f"y_{tgt}"]).to_csv(C.PROCESSED / f"mos_training_rows_{tgt}_{TAG}.csv")

NWP_DIR = C.RAW / "weather_forecast_archive"
nwp_rows = []
for h in range(1, 8):
    f = NWP_DIR / f"forecast_issued_{h}d_before.csv"
    hh = pd.read_csv(f, parse_dates=["time"]).set_index("time")
    nwp = bdd.daily_weather(hh)
    # weather source = observed up to 2025, NWP (issued h days earlier) for 2026 target days
    wx = cams[FUTURE_WEATHER].copy()
    wx.loc[nwp.index.intersection(wx.index), FUTURE_WEATHER] = nwp[FUTURE_WEATHER]
    wx = wx[wx.index.isin(nwp.index) | (wx.index <= "2025-12-31")]
    nwp_rows.append(rows_for(h, wx.reindex(pd.date_range(cams.index.min(), cams.index.max()))))
R_nwp = pd.concat(nwp_rows)

summary = {}
for tgt in GROUND_TARGET:
    print(f"=== target: ground {tgt} ===")
    allP = []
    for scheme in ["LOMO", "FWD"]:
        P = run_cv(R_oracle, tgt, scheme)
        P["scheme"] = scheme; allP.append(P)
        s = score(P, tgt).sort_values("MAE")
        s.round(3).to_csv(RES / f"{tgt}_{scheme}_summary.csv", index=False)
        print(scheme); print(s[["model", "MAE", "RMSE", "R2", "bias", "cat_accuracy", "cat_f1_macro", "cat_precision_weighted", "n"]].round(3).to_string(index=False))
        score(P, tgt, by_h=True).round(3).to_csv(RES / f"{tgt}_{scheme}_by_horizon.csv", index=False)
    P_all = pd.concat(allP); P_all.to_csv(RES / f"{tgt}_cv_predictions.csv", index=False)

    # realistic: LOMO models applied to NWP-driven rows (h <= 7)
    Ro = R_oracle.dropna(subset=[f"y_{tgt}"]); Rn = R_nwp.dropna(subset=[f"y_{tgt}"])
    mo = Ro.target_date.dt.to_period("M").astype(str).replace({"2026-01": "2026-02"})
    mn = Rn.target_date.dt.to_period("M").astype(str).replace({"2026-01": "2026-02"})
    # selection rule: lowest average MAE over the two CV schemes (robust to both
    # interpolation (LOMO) and strict forward use (FWD)); ablation rows excluded
    cand = candidates(tgt)
    lomo_s = pd.read_csv(RES / f"{tgt}_LOMO_summary.csv").set_index("model").MAE
    fwd_s = pd.read_csv(RES / f"{tgt}_FWD_summary.csv").set_index("model").MAE
    sel = ((lomo_s + fwd_s) / 2).loc[[c for c in cand if "ablation" not in c]].sort_values()
    sel.round(3).rename("mean_MAE_LOMO_FWD").to_csv(RES / f"{tgt}_selection.csv")
    best_name = sel.index[0]
    print("selected:", best_name); print(sel.round(2))
    mk, feats = cand[best_name]
    rp = []
    for m in sorted(mo.unique()):
        model = mk().fit(Ro[mo != m][feats], Ro[mo != m][f"y_{tgt}"])
        te = Rn[mn == m]
        if len(te):
            rp.append(pd.DataFrame({"h": te.h.values, "actual": te[f"y_{tgt}"].values, "pred": np.clip(model.predict(te[feats]), 0, None),
                                    "raw": te[f"s1_{tgt}"].values}))
    rp = pd.concat(rp)
    real = pd.DataFrame([{"h": h, "MOS_MAE_real_NWP": metrics(g.actual, g.pred, tgt)["MAE"],
                          "MOS_R2_real_NWP": metrics(g.actual, g.pred, tgt)["R2"],
                          "MOS_cat_acc_real_NWP": metrics(g.actual, g.pred, tgt)["cat_accuracy"],
                          "raw_stage1_MAE_real_NWP": metrics(g.actual, g.raw, tgt)["MAE"]} for h, g in rp.groupby("h")])
    lomo_h = pd.read_csv(RES / f"{tgt}_LOMO_by_horizon.csv")
    real = real.merge(lomo_h[lomo_h.model == best_name][["h", "MAE", "R2"]].rename(columns={"MAE": "MOS_MAE_oracle", "R2": "MOS_R2_oracle"}), on="h")
    real.round(3).to_csv(RES / f"{tgt}_realistic_nwp_eval.csv", index=False)
    print("realistic (real weather forecasts):"); print(real.round(2).to_string(index=False))

    # final model on all rows + per-horizon residual quantiles from LOMO
    final = mk().fit(Ro[feats], Ro[f"y_{tgt}"])
    lp = P_all[(P_all.scheme == "LOMO") & (P_all.model == best_name)]
    q = {int(h): (float((g.actual - g.pred).quantile(0.1)), float((g.actual - g.pred).quantile(0.9))) for h, g in lp.groupby("h")}
    q_nog = {}
    mk2, feats2 = cand["Linear bias correction of stage-1"]
    final_nog = mk2().fit(Ro[feats2], Ro[f"y_{tgt}"])
    lp2 = P_all[(P_all.scheme == "LOMO") & (P_all.model == "Linear bias correction of stage-1")]
    q_nog = {int(h): (float((g.actual - g.pred).quantile(0.1)), float((g.actual - g.pred).quantile(0.9))) for h, g in lp2.groupby("h")}
    joblib.dump({"model": final, "features": feats, "residual_q": q,
                 "fallback_model": final_nog, "fallback_features": feats2, "fallback_residual_q": q_nog,
                 "ground_latency_days": L, "trained_on": [str(Ro.target_date.min().date()), str(Ro.target_date.max().date())],
                 "n_rows": len(Ro), "name": best_name}, MOD / f"mos_{tgt}_{TAG}.joblib")
    coef = pd.Series(np.ravel(final[-1].coef_)[:len(feats)], index=feats).sort_values(key=abs, ascending=False)
    coef["intercept"] = float(final[-1].intercept_)
    coef.round(3).to_csv(RES / f"{tgt}_ridge_standardised_coefficients.csv")
    summary[tgt] = {"selected": best_name, "rows": len(Ro), "ground_latency_days": L, "selection_mean_MAE": sel.round(3).to_dict()}

    # ---------------- figures
    lo = pd.read_csv(RES / f"{tgt}_LOMO_by_horizon.csv")
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for name, g in lo.groupby("model"):
        if name == "Ground mean of training months":
            continue
        ax.plot(g.h, g.MAE, "o-" if "MOS" in name else "--", label=name, lw=2 if name == best_name else 1)
    ax.plot(real.h, real.MOS_MAE_real_NWP, "k^-", label="Ridge-MOS with REAL weather forecasts")
    ax.set(title=f"Ground {tgt}: MAE vs horizon (leave-one-month-out, 2026)", xlabel="horizon (days)", ylabel="MAE")
    ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(FIG / f"{tgt}_mae_vs_horizon.png", dpi=130); plt.close(fig)

    fig, axes = plt.subplots(3, 1, figsize=(15, 10), sharex=True)
    for ax, h in zip(axes, [1, 7, 15]):
        g = lp[lp.h == h].sort_values("target_date")
        raw = P_all[(P_all.scheme == "LOMO") & (P_all.model == "Raw stage-1 forecast (uncalibrated)") & (P_all.h == h)].sort_values("target_date")
        lo_, hi_ = q[h]
        ax.fill_between(g.target_date, g.pred + lo_, g.pred + hi_, color="#2ca02c", alpha=0.2, label="80% interval")
        ax.plot(g.target_date, g.actual, "k.-", lw=1, label="ground (CPCB Bapunagar)")
        ax.plot(raw.target_date, raw.pred, "-", color="#1f77b4", lw=0.8, alpha=0.7, label="uncalibrated CAMS-based forecast")
        ax.plot(g.target_date, g.pred, "-", color="#2ca02c", lw=1.5, label="calibrated forecast (MOS)")
        ax.set_title(f"ground {tgt}: {h}-day-ahead, leave-one-month-out predictions"); ax.legend(fontsize=7, loc="upper right")
    fig.tight_layout(); fig.savefig(FIG / f"{tgt}_calibrated_vs_actual.png", dpi=130); plt.close(fig)

    if tgt == "aqi":
        fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
        for ax, (name, ttl) in zip(axes, [("Raw stage-1 forecast (uncalibrated)", "uncalibrated"), (best_name, "calibrated (MOS)")]):
            g = P_all[(P_all.scheme == "LOMO") & (P_all.model == name)]
            cy, cp = categorize(g.actual, tgt), categorize(g.pred, tgt)
            labels = [c for c in CATEGORY_ORDER if c in set(cy) | set(cp)]
            cm = pd.crosstab(pd.Categorical(cy, labels), pd.Categorical(cp, labels), dropna=False)
            sns.heatmap(cm, annot=True, fmt="d", cmap="Greens", ax=ax, cbar=False)
            ax.set(title=f"{ttl}: accuracy {np.mean(cy == cp):.2f} (all horizons)", xlabel="predicted", ylabel="actual (ground)")
        fig.tight_layout(); fig.savefig(FIG / "aqi_category_confusion_raw_vs_calibrated.png", dpi=130); plt.close(fig)

(RES / "run_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print("done")
