"""Indian National Air Quality Index (NAQI) as defined by CPCB (2014).

Sub-index for each pollutant is linear interpolation between breakpoints:
    I = I_lo + (C - C_lo) * (I_hi - I_lo) / (C_hi - C_lo)
AQI = max(sub-indices), valid only if >= 3 pollutants are available and at
least one of them is PM10 or PM2.5.

Averaging periods (CPCB): PM10, PM2.5, NO2, SO2 -> 24-h mean;
                          CO, O3              -> maximum 8-h running mean.
Units: ug/m3 for all except CO in mg/m3.
"""
import numpy as np
import pandas as pd

# (C_lo, C_hi, I_lo, I_hi). The last "500" segment upper concentration follows
# the widely used CPCB calculator convention.
BREAKPOINTS = {
    "pm10":  [(0, 50, 0, 50), (50, 100, 50, 100), (100, 250, 100, 200), (250, 350, 200, 300), (350, 430, 300, 400), (430, 510, 400, 500)],
    "pm2_5": [(0, 30, 0, 50), (30, 60, 50, 100), (60, 90, 100, 200), (90, 120, 200, 300), (120, 250, 300, 400), (250, 380, 400, 500)],
    "no2":   [(0, 40, 0, 50), (40, 80, 50, 100), (80, 180, 100, 200), (180, 280, 200, 300), (280, 400, 300, 400), (400, 520, 400, 500)],
    "so2":   [(0, 40, 0, 50), (40, 80, 50, 100), (80, 380, 100, 200), (380, 800, 200, 300), (800, 1600, 300, 400), (1600, 2400, 400, 500)],
    "o3":    [(0, 50, 0, 50), (50, 100, 50, 100), (100, 168, 100, 200), (168, 208, 200, 300), (208, 748, 300, 400), (748, 1000, 400, 500)],
    "co":    [(0, 1.0, 0, 50), (1.0, 2.0, 50, 100), (2.0, 10, 100, 200), (10, 17, 200, 300), (17, 34, 300, 400), (34, 50, 400, 500)],
}

CATEGORIES = [(0, 50, "Good"), (50, 100, "Satisfactory"), (100, 200, "Moderate"),
              (200, 300, "Poor"), (300, 400, "Very Poor"), (400, 501, "Severe")]
CATEGORY_ORDER = [c[2] for c in CATEGORIES]


def sub_index(conc, pollutant):
    """Vectorised sub-index; NaN where concentration is NaN."""
    c = np.asarray(conc, dtype=float)
    c = np.where(c < 0, 0.0, c)  # negative model outputs -> 0 (NaN preserved)
    out = np.full(c.shape, np.nan)
    for c_lo, c_hi, i_lo, i_hi in BREAKPOINTS[pollutant]:
        m = (c >= c_lo) & (c <= c_hi) & np.isnan(out)
        out[m] = i_lo + (c[m] - c_lo) * (i_hi - i_lo) / (c_hi - c_lo)
    out[c > BREAKPOINTS[pollutant][-1][1]] = 500.0
    return out


def concentration_from_subindex(si, pollutant):
    """Inverse of sub_index (piecewise linear), e.g. for feeds that publish sub-indices."""
    s = np.asarray(si, dtype=float)
    out = np.full(s.shape, np.nan)
    for c_lo, c_hi, i_lo, i_hi in BREAKPOINTS[pollutant]:
        m = (s >= i_lo) & (s <= i_hi) & np.isnan(out)
        out[m] = c_lo + (s[m] - i_lo) * (c_hi - c_lo) / (i_hi - i_lo)
    return out


def aqi_from_daily(df):
    """df has daily columns pm10, pm2_5, no2, so2 (24-h mean), o3_8h, co_8h (mg/m3).
    Returns DataFrame with sub-indices, AQI, prominent pollutant and category."""
    sub = pd.DataFrame(index=df.index)
    mapping = {"pm10": "pm10", "pm2_5": "pm2_5", "no2": "no2", "so2": "so2", "o3_8h": "o3", "co_8h": "co"}
    for col, pol in mapping.items():
        sub[f"si_{pol}"] = sub_index(df[col], pol)
    n_valid = sub.notna().sum(axis=1)
    has_pm = sub[["si_pm10", "si_pm2_5"]].notna().any(axis=1)
    aqi = sub.max(axis=1)
    aqi[(n_valid < 3) | ~has_pm] = np.nan
    sub["aqi"] = aqi.round(1)
    prom = sub.filter(like="si_").fillna(-1).idxmax(axis=1).str.replace("si_", "")
    sub["prominent_pollutant"] = prom.where(sub["aqi"].notna())
    sub["aqi_category"] = aqi_category(sub["aqi"])
    return sub


def aqi_category(aqi):
    a = pd.Series(np.asarray(aqi, dtype=float))
    labels = pd.cut(a, bins=[-0.01, 50, 100, 200, 300, 400, 1e9], labels=CATEGORY_ORDER)
    return pd.Series(labels.astype(object).values, index=getattr(aqi, "index", None))
