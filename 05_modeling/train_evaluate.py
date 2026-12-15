"""Phase 5: train, select and evaluate 1-15 day AQI / PM2.5 forecasting models.

Protocol (strictly chronological, split on the TARGET date):
  train  : target date <= 2025-06-30
  valid  : 2025-07-01 .. 2025-12-31   -> model selection, tuning, ablations
  test   : 2026-01-01 .. last day     -> touched once, after selection,
                                         with models refit on train+valid

Direct strategy: one model per horizon h = 1..15.

Outputs: 05_modeling/results/*.csv|json, 05_modeling/figures/*.png,
         05_modeling/models/<target>/h<h>.joblib
"""
import sys, json, time, warnings
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (mean_absolute_error, mean_squared_error, r2_score, accuracy_score,
                             precision_recall_fscore_support, confusion_matrix)
from lightgbm import LGBMRegressor
from xgboost import XGBRegressor

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.features import build_supervised
from common.aqi import aqi_category, sub_index, CATEGORY_ORDER

warnings.filterwarnings("ignore")
RES = C.MODEL_DIR / "results"; RES.mkdir(exist_ok=True)
FIG = C.MODEL_DIR / "figures"; FIG.mkdir(exist_ok=True)
MOD = C.MODEL_DIR / "models"; MOD.mkdir(exist_ok=True)
HORIZONS = range(1, C.HORIZON_DAYS + 1)
TARGETS = ["aqi", "pm2_5"]
WARMUP_DAYS = 60  # rolling windows need history

df = pd.read_csv(C.PROCESSED / "daily_bhayli.csv", parse_dates=["date"], index_col="date")


# ------------------------------------------------------------------ helpers
def categorize(values, target):
    v = np.asarray(values, dtype=float)
    if target == "pm2_5":
        v = sub_index(v, "pm2_5")  # category of the PM2.5 sub-index (CPCB breakpoints)
    return aqi_category(pd.Series(v)).values


def metrics(y, p, target):
    y, p = np.asarray(y, float), np.clip(np.asarray(p, float), 0, None)  # concentrations/AQI cannot be negative
    cy, cp = categorize(y, target), categorize(p, target)
    labels = [c for c in CATEGORY_ORDER if c in set(cy) | set(cp)]
    pr, rc, f1, _ = precision_recall_fscore_support(cy, cp, labels=labels, average="macro", zero_division=0)
    pw, _, f1w, _ = precision_recall_fscore_support(cy, cp, labels=labels, average="weighted", zero_division=0)
    rank = {c: i for i, c in enumerate(CATEGORY_ORDER)}
    within1 = np.mean([abs(rank[a] - rank[b]) <= 1 for a, b in zip(cy, cp)])
    return {
        "MAE": mean_absolute_error(y, p), "RMSE": float(np.sqrt(mean_squared_error(y, p))),
        "R2": r2_score(y, p), "MAPE_%": float(np.mean(np.abs((y - p) / np.maximum(y, 1))) * 100),
        "bias": float(np.mean(p - y)),
        "cat_accuracy": accuracy_score(cy, cp), "cat_precision_macro": pr, "cat_recall_macro": rc,
        "cat_f1_macro": f1, "cat_precision_weighted": pw, "cat_f1_weighted": f1w,
        "cat_within_1": float(within1), "n": len(y),
    }


def climatology(train_y, dates, window=15):
    """Mean of the training target over a +/-window day-of-year band."""
    doy = train_y.index.dayofyear.values
    vals = train_y.values
    table = {}
    for d in range(1, 367):
        dist = np.minimum(np.abs(doy - d), 366 - np.abs(doy - d))
        table[d] = vals[dist <= window].mean()
    return np.array([table[d] for d in pd.DatetimeIndex(dates).dayofyear])


def make_models(params=None):
    p = {"n_estimators": 500, "learning_rate": 0.03, "num_leaves": 15, "min_child_samples": 20,
         "subsample": 0.8, "subsample_freq": 1, "colsample_bytree": 0.7, "reg_lambda": 1.0}
    if params: p.update(params)
    return {
        "Ridge": lambda: make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=10.0)),
        "RandomForest": lambda: make_pipeline(SimpleImputer(strategy="median"),
                                              RandomForestRegressor(n_estimators=300, min_samples_leaf=3, max_features=0.5,
                                                                    n_jobs=-1, random_state=C.SEED)),
        "XGBoost": lambda: XGBRegressor(n_estimators=500, learning_rate=0.03, max_depth=4, subsample=0.8,
                                        colsample_bytree=0.7, min_child_weight=5, reg_lambda=1.0,
                                        random_state=C.SEED, n_jobs=-1),
        "LightGBM": lambda: LGBMRegressor(**p, random_state=C.SEED, verbose=-1),
    }


def dataset(target, h, fw, fires=False):
    X, y, td = build_supervised(df, target, h, use_future_weather=fw, use_fires=fires)
    m = X.assign(_y=y, _td=td).iloc[WARMUP_DAYS:].dropna(subset=["_y"])
    if fw:  # need target-day weather
        m = m.dropna(subset=[c for c in m.columns if c.startswith("t_wx_")])
    return m.drop(columns=["_y", "_td"]), m["_y"], m["_td"]


def split(td):
    tr = td <= C.TRAIN_END
    va = (td > C.TRAIN_END) & (td <= C.VALID_END)
    te = td > C.VALID_END
    return tr, va, te


FEATURE_SETS = {"AR+calendar": False, "AR+calendar+weather": True}

# ------------------------------------------------------------------ 1. tuning (LightGBM, validation only)
print("=== 1. LightGBM tuning on validation (h = 1, 7, 15) ===")
grid = [{"num_leaves": nl, "learning_rate": lr, "n_estimators": ne, "min_child_samples": mc}
        for nl in (7, 15, 31) for lr, ne in ((0.03, 500), (0.01, 1200)) for mc in (10, 30)]
tune_rows = []
for target in TARGETS:
    for gi, g in enumerate(grid):
        maes = []
        for h in (1, 7, 15):
            X, y, td = dataset(target, h, fw=True)
            tr, va, _ = split(td)
            m = make_models(g)["LightGBM"]().fit(X[tr], y[tr])
            maes.append(mean_absolute_error(y[va], m.predict(X[va])))
        tune_rows.append({"target": target, **g, "val_MAE_mean": np.mean(maes)})
tune = pd.DataFrame(tune_rows)
tune.round(3).to_csv(RES / "lightgbm_tuning.csv", index=False)
best_params = {t: tune[tune.target == t].sort_values("val_MAE_mean").iloc[0][["num_leaves", "learning_rate", "n_estimators", "min_child_samples"]].to_dict()
               for t in TARGETS}
for t in best_params:
    best_params[t] = {k: (int(v) if k != "learning_rate" else float(v)) for k, v in best_params[t].items()}
print(json.dumps(best_params, indent=1))

# ------------------------------------------------------------------ 2. model comparison on validation
print("=== 2. Model comparison on validation ===")
val_rows = []
for target in TARGETS:
    for fs_name, fw in FEATURE_SETS.items():
        for h in HORIZONS:
            X, y, td = dataset(target, h, fw)
            tr, va, _ = split(td)
            clim = climatology(y[tr].set_axis(td[tr]), td[va])
            val_rows.append({"target": target, "features": fs_name, "model": "Persistence", "h": h, **metrics(y[va], X.loc[va, "y_lag0"], target)})
            val_rows.append({"target": target, "features": fs_name, "model": "Climatology", "h": h, **metrics(y[va], clim, target)})
            for name, mk in make_models(best_params[target]).items():
                m = mk().fit(X[tr], y[tr])
                val_rows.append({"target": target, "features": fs_name, "model": name, "h": h, **metrics(y[va], m.predict(X[va]), target)})
        print(target, fs_name, "done")
val = pd.DataFrame(val_rows)
val.round(4).to_csv(RES / "validation_metrics_by_horizon.csv", index=False)
val_sum = val.groupby(["target", "features", "model"])[["MAE", "RMSE", "R2", "cat_accuracy", "cat_f1_macro"]].mean().round(3)
val_sum.to_csv(RES / "validation_summary.csv")
print(val_sum)

# ------------------------------------------------------------------ 3. fire ablation (ISRO Bhuvan fires, validation + test)
print("=== 3. Fire-feature ablation ===")
abl = []
for target in TARGETS:
    for fires in (False, True):
        for h in HORIZONS:
            X, y, td = dataset(target, h, fw=True, fires=fires)
            tr, va, te = split(td)
            m = make_models(best_params[target])["LightGBM"]().fit(X[tr], y[tr])
            abl.append({"target": target, "fires": fires, "h": h, "set": "validation", **metrics(y[va], m.predict(X[va]), target)})
            m = make_models(best_params[target])["LightGBM"]().fit(X[tr | va], y[tr | va])
            abl.append({"target": target, "fires": fires, "h": h, "set": "test", **metrics(y[te], m.predict(X[te]), target)})
abl = pd.DataFrame(abl)
abl_sum = abl.groupby(["target", "set", "fires"])[["MAE", "RMSE", "R2", "cat_accuracy"]].mean().round(3)
abl_sum.to_csv(RES / "fire_ablation.csv")
print(abl_sum)

# ------------------------------------------------------------------ 4. selection
sel = {}
for target in TARGETS:
    for fs_name in FEATURE_SETS:
        s = val_sum.loc[(target, fs_name)]
        sel[(target, fs_name)] = s[~s.index.isin(["Persistence", "Climatology"])]["MAE"].idxmin()
print("Selected (lowest mean validation MAE):", sel)

# ------------------------------------------------------------------ 5. final test (refit on train+valid)
print("=== 5. Held-out test 2026 ===")
test_rows, preds, intervals, importances = [], [], {}, {}
for target in TARGETS:
    for fs_name, fw in FEATURE_SETS.items():
        for h in HORIZONS:
            X, y, td = dataset(target, h, fw)
            tr, va, te = split(td)
            trva = tr | va
            # residual quantiles for prediction intervals: model fit on train, residuals on valid
            best = sel[(target, fs_name)]
            mval = make_models(best_params[target])[best]().fit(X[tr], y[tr])
            res = y[va] - mval.predict(X[va])
            clim = climatology(y[trva].set_axis(td[trva]), td[te])
            out = {"Persistence": X.loc[te, "y_lag0"].values, "Climatology": clim}
            for name, mk in make_models(best_params[target]).items():
                m = mk().fit(X[trva], y[trva])
                out[name] = m.predict(X[te])
                if name == best:
                    intervals[f"{target}|{fs_name}|{h}"] = (float(res.quantile(0.1)), float(res.quantile(0.9)))
                    if fs_name == "AR+calendar+weather":
                        d = MOD / target; d.mkdir(exist_ok=True)
                        joblib.dump({"model": m, "features": list(X.columns), "model_name": name,
                                     "residual_q10": float(res.quantile(0.1)), "residual_q90": float(res.quantile(0.9)),
                                     "params": best_params[target], "trained_until": str(td[trva].max().date())},
                                    d / f"h{h}.joblib")
                if name == "LightGBM" and fs_name == "AR+calendar+weather":
                    importances[(target, h)] = pd.Series(m.feature_importances_, index=X.columns)
            for name, p in out.items():
                p = np.clip(np.asarray(p, float), 0, None)
                test_rows.append({"target": target, "features": fs_name, "model": name, "h": h,
                                  "selected": name == best, **metrics(y[te], p, target)})
                preds.append(pd.DataFrame({"target": target, "features": fs_name, "model": name, "h": h,
                                           "origin": X.index[te], "target_date": td[te].values,
                                           "actual": y[te].values, "pred": p}))
        print(target, fs_name, "done")
test = pd.DataFrame(test_rows)
test.round(4).to_csv(RES / "test_metrics_by_horizon.csv", index=False)
pd.concat(preds).to_csv(RES / "test_predictions.csv", index=False)
test_sum = test.groupby(["target", "features", "model"])[["MAE", "RMSE", "R2", "MAPE_%", "bias", "cat_accuracy",
                                                           "cat_precision_macro", "cat_recall_macro", "cat_f1_macro",
                                                           "cat_precision_weighted", "cat_within_1"]].mean().round(3)
test_sum.to_csv(RES / "test_summary.csv")
print(test_sum)

# ------------------------------------------------------------------ 6. figures
for target in TARGETS:
    t = test[(test.target == target)]
    fig, axes = plt.subplots(1, 3, figsize=(17, 4.5))
    for ax, metric in zip(axes, ["MAE", "R2", "cat_accuracy"]):
        for (fs, mdl), g in t.groupby(["features", "model"]):
            if mdl in ("RandomForest", "XGBoost", "Ridge") and fs == "AR+calendar":
                continue
            ls = "-" if fs == "AR+calendar+weather" else "--"
            ax.plot(g.h, g[metric], ls, marker=".", label=f"{mdl} [{fs}]")
        ax.set(title=f"{target}: test {metric} vs horizon", xlabel="horizon (days)")
    axes[0].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(FIG / f"{target}_test_metrics_vs_horizon.png", dpi=130); plt.close(fig)

    P = pd.concat(preds)
    fs = "AR+calendar+weather"; best = sel[(target, fs)]
    fig, axes = plt.subplots(3, 1, figsize=(15, 10), sharex=True)
    for ax, h in zip(axes, [1, 7, 15]):
        g = P[(P.target == target) & (P.features == fs) & (P.model == best) & (P.h == h)]
        lo, hi = intervals[f"{target}|{fs}|{h}"]
        ax.fill_between(g.target_date, g.pred + lo, g.pred + hi, color="#4c78a8", alpha=0.2, label="80% interval")
        ax.plot(g.target_date, g.actual, "k-", lw=1, label="actual")
        ax.plot(g.target_date, g.pred, "-", color="#d62728", lw=1.2, label=f"{best} forecast")
        ax.set_title(f"{target}: {h}-day-ahead forecast vs actual (test 2026)"); ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / f"{target}_forecast_vs_actual_test.png", dpi=130); plt.close(fig)

    # confusion matrices for h = 1, 7, 15
    fig, axes = plt.subplots(1, 3, figsize=(17, 4.8))
    for ax, h in zip(axes, [1, 7, 15]):
        g = P[(P.target == target) & (P.features == fs) & (P.model == best) & (P.h == h)]
        cy, cp = categorize(g.actual, target), categorize(g.pred, target)
        labels = [c for c in CATEGORY_ORDER if c in set(cy) | set(cp)]
        cm = confusion_matrix(cy, cp, labels=labels)
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", xticklabels=labels, yticklabels=labels, ax=ax, cbar=False)
        ax.set(title=f"{target} category, h={h} (acc {np.mean(cy == cp):.2f})", xlabel="predicted", ylabel="actual")
    fig.tight_layout(); fig.savefig(FIG / f"{target}_confusion_matrices.png", dpi=130); plt.close(fig)

    if (target, 1) in importances:
        imp = pd.DataFrame({h: importances[(target, h)] for h in [1, 7, 15] if (target, h) in importances})
        imp = (imp / imp.sum()).sort_values(1, ascending=False).head(20)
        imp.to_csv(RES / f"{target}_feature_importance.csv")
        fig, ax = plt.subplots(figsize=(9, 7))
        imp.iloc[::-1].plot(kind="barh", ax=ax); ax.set(title=f"{target}: LightGBM split importance (top 20)", xlabel="share")
        fig.tight_layout(); fig.savefig(FIG / f"{target}_feature_importance.png", dpi=130); plt.close(fig)

summary = {
    "selected_models": {f"{k[0]}|{k[1]}": v for k, v in sel.items()},
    "lightgbm_params": best_params,
    "split": {"train_end": C.TRAIN_END, "valid_end": C.VALID_END,
              "test_start": "2026-01-01", "test_end": str(df.index.max().date())},
    "prediction_interval_residuals_q10_q90": intervals,
}
(RES / "run_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print("done")
