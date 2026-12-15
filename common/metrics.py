"""Regression + CPCB-category metrics shared by the modelling phases."""
import numpy as np
import pandas as pd
from sklearn.metrics import (mean_absolute_error, mean_squared_error, r2_score, accuracy_score,
                             precision_recall_fscore_support)

from common.aqi import aqi_category, sub_index, CATEGORY_ORDER


def categorize(values, target):
    v = np.asarray(values, dtype=float)
    if target == "pm2_5":
        v = sub_index(v, "pm2_5")
    return aqi_category(pd.Series(v)).values


def metrics(y, p, target):
    y, p = np.asarray(y, float), np.clip(np.asarray(p, float), 0, None)
    cy, cp = categorize(y, target), categorize(p, target)
    labels = [c for c in CATEGORY_ORDER if c in set(cy) | set(cp)]
    pr, rc, f1, _ = precision_recall_fscore_support(cy, cp, labels=labels, average="macro", zero_division=0)
    pw, _, f1w, _ = precision_recall_fscore_support(cy, cp, labels=labels, average="weighted", zero_division=0)
    rank = {c: i for i, c in enumerate(CATEGORY_ORDER)}
    return {
        "MAE": mean_absolute_error(y, p), "RMSE": float(np.sqrt(mean_squared_error(y, p))),
        "R2": r2_score(y, p), "MAPE_%": float(np.mean(np.abs((y - p) / np.maximum(y, 1))) * 100),
        "bias": float(np.mean(p - y)), "cat_accuracy": accuracy_score(cy, cp),
        "cat_precision_macro": pr, "cat_recall_macro": rc, "cat_f1_macro": f1,
        "cat_precision_weighted": pw, "cat_f1_weighted": f1w,
        "cat_within_1": float(np.mean([abs(rank[a] - rank[b]) <= 1 for a, b in zip(cy, cp)])), "n": len(y),
    }
