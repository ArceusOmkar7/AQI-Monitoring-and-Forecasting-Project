"""Phase 4: build supervised feature matrices and document every feature.

Outputs (04_feature_engineering/output/):
  feature_catalog.csv               - every feature, its group and when it is known
  features_aqi_h1.csv, ..._h15.csv  - example supervised matrices (h = 1, 7, 15)
  feature_target_correlation.csv    - Spearman r of each feature with AQI(t+h)
"""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.features import build_supervised

OUT = C.FE_DIR / "output"; OUT.mkdir(exist_ok=True)
df = pd.read_csv(C.PROCESSED / "daily_bhayli.csv", parse_dates=["date"], index_col="date")


def group_of(name):
    if name.startswith("y_"): return "A. target history (known at t)"
    if name.startswith("wx_"): return "A. recent weather (known at t)"
    if name.startswith("fire"): return "D. satellite fires, ISRO Bhuvan (known at t; ablation only)"
    if name.startswith("t_wx_"): return "C. target-day weather (NWP forecast at inference)"
    if name.startswith("t_"): return "B. target-day calendar (always known)"
    if name == "horizon": return "meta"
    return "A. other pollutants (known at t)"


X, y, _ = build_supervised(df, "aqi", 1, use_future_weather=True, use_fires=True)
cat = pd.DataFrame({"feature": X.columns, "group": [group_of(c) for c in X.columns]})
cat.to_csv(OUT / "feature_catalog.csv", index=False)
print(cat.group.value_counts())

corrs = {}
for h in [1, 7, 15]:
    X, y, td = build_supervised(df, "aqi", h, use_future_weather=True, use_fires=True)
    m = X.assign(y=y, target_date=td).dropna(subset=["y"])
    m.to_csv(OUT / f"features_aqi_h{h}.csv")
    corrs[f"h{h}"] = m.drop(columns=["target_date", "horizon"]).corr(method="spearman")["y"].drop("y")
cr = pd.DataFrame(corrs).round(3)
cr["group"] = [group_of(c) for c in cr.index]
cr.sort_values("h15", key=abs, ascending=False).to_csv(OUT / "feature_target_correlation.csv")
print(cr.sort_values("h15", key=abs, ascending=False).head(15))
