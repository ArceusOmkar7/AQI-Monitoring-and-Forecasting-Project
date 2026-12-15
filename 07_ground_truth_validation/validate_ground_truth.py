"""Phase 7: validate the team data pack and measure how far CAMS is from ground truth.

 1. Bapunagar (CPCB CAAQMS) ground AQI recomputed from raw hourly data and
    checked against the official CPCB daily bulletin.
 2. Unit-label switch on 7 Dec 2026 checked for continuity.
 3. CAMS (at Bhayli) vs ground: bias, ratio, correlation for every pollutant,
    AQI level, prominent pollutant.
 4. Long-term level check: CPCB NAMP annual means 2017-2021 vs CAMS vs ground 2026.
 5. Weather-point check: our ERA5 at Bhayli vs the team's ERA5 at city centre.

Outputs: figures/, tables/, data/processed/ground_bapunagar_daily.csv
"""
import sys, json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.ground import load_hourly, daily, load_bulletin
from common.aqi import CATEGORY_ORDER

FIG = C.GROUND_DIR / "figures"; FIG.mkdir(exist_ok=True)
TAB = C.GROUND_DIR / "tables"; TAB.mkdir(exist_ok=True)
sns.set_theme(style="whitegrid")
F = {}


def save(fig, name):
    fig.tight_layout(); fig.savefig(FIG / name, dpi=130); plt.close(fig); print("saved", name)


def haversine_km(a, b, c, d):
    a, b, c, d = map(np.radians, (a, b, c, d))
    return 6371 * 2 * np.arcsin(np.sqrt(np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2))


# ---------------------------------------------------------------- 1. ground AQI vs bulletin
hourly = load_hourly()
g = daily(hourly)
g.to_csv(C.PROCESSED / "ground_bapunagar_daily.csv")
bul = load_bulletin()
j = g[["aqi", "prominent_pollutant"]].join(bul.rename(columns={"aqi": "bulletin_aqi", "prominent_pollutant": "bulletin_prom"}), how="inner").dropna(subset=["aqi", "bulletin_aqi"])
F["station_distance_from_bhayli_km"] = round(float(haversine_km(C.LAT, C.LON, 22.320153, 73.216285)), 1)
F["ground_days_with_aqi"] = int(g.aqi.notna().sum())
F["ground_period"] = [str(g.index.min().date()), str(g.index.max().date())]
F["computed_vs_bulletin"] = {"n_days": len(j), "pearson_r": round(float(j.aqi.corr(j.bulletin_aqi)), 3),
                             "mean_diff": round(float((j.aqi - j.bulletin_aqi).mean()), 1),
                             "MAE": round(float((j.aqi - j.bulletin_aqi).abs().mean()), 1),
                             "same_category_%": round(float((pd.cut(j.aqi, [-1, 50, 100, 200, 300, 400, 999]).astype(str) ==
                                                             pd.cut(j.bulletin_aqi, [-1, 50, 100, 200, 300, 400, 999]).astype(str)).mean() * 100), 1)}
fig, ax = plt.subplots(1, 2, figsize=(15, 4.5), gridspec_kw={"width_ratios": [2.3, 1]})
ax[0].plot(g.index, g.aqi, "k-", lw=1, label="Bapunagar AQI (recomputed from hourly data)")
ax[0].plot(bul.index, bul.aqi, ".", color="#d62728", ms=4, label="CPCB official daily bulletin (Vadodara)")
ax[0].set(title="Ground AQI, Vadodara 2026", ylabel="AQI"); ax[0].legend()
ax[1].scatter(j.bulletin_aqi, j.aqi, s=8, alpha=0.6); m = max(j.max(numeric_only=True)); ax[1].plot([0, m], [0, m], "r--")
ax[1].set(xlabel="CPCB bulletin AQI", ylabel="recomputed AQI", title=f"r = {F['computed_vs_bulletin']['pearson_r']}, MAE = {F['computed_vs_bulletin']['MAE']}")
save(fig, "01_ground_aqi_vs_cpcb_bulletin.png")

# ---------------------------------------------------------------- 2. unit-label switch continuity
raw = pd.read_csv(C.RAW_GROUND / "bapunagar_hourly.csv", parse_dates=["hour"]).set_index("hour")
win = hourly.loc["2026-11-30":"2026-12-10", ["co", "no2", "so2"]].resample("D").mean()
win.round(2).to_csv(TAB / "unit_switch_continuity.csv")
co_cols = [c for c in raw.columns if c.startswith("co|")]
ppb_col = [c for c in co_cols if c.endswith("ppb")][0]; ug_col = [c for c in co_cols if not c.endswith("ppb")][0]
F["co_label_ppb_until"] = str(raw[ppb_col].last_valid_index()); F["co_label_ugm3_from"] = str(raw[ug_col].first_valid_index())
F["co_hours_with_both_labels"] = int(raw[[ppb_col, ug_col]].dropna().shape[0])
F["unit_argument"] = "CO of ~2 ppb is physically impossible (ambient CO is hundreds of ppb); values are mg/m3. No jump across the switch."
fig, ax = plt.subplots(figsize=(10, 3.8))
for c in win: ax.plot(win.index, win[c] / win[c].mean(), "o-", label=c)
ax.axvline(pd.Timestamp("2026-12-07"), color="r", ls="--", label="label changes ppb -> ug/m3")
ax.set(title="Daily means around the unit-label change (normalised): no jump = values were already native units"); ax.legend()
save(fig, "02_unit_switch_continuity.png")

# ---------------------------------------------------------------- 3. CAMS vs ground
cams = pd.read_csv(C.PROCESSED / "daily_bhayli.csv", parse_dates=["date"], index_col="date")
pairs = [("pm2_5", "PM2.5 ug/m3"), ("pm10", "PM10 ug/m3"), ("no2", "NO2 ug/m3"), ("so2", "SO2 ug/m3"),
         ("co_8h", "CO 8-h max mg/m3"), ("o3_8h", "O3 8-h max ug/m3"), ("aqi", "AQI")]
rows = []
fig, axes = plt.subplots(2, 4, figsize=(18, 8.5))
for ax, (c, lbl) in zip(axes.flat, pairs):
    k = pd.DataFrame({"ground": g[c], "cams": cams[c]}).dropna()
    rows.append({"variable": lbl, "n_days": len(k), "ground_mean": k.ground.mean(), "cams_mean": k.cams.mean(),
                 "ratio_ground_to_cams": k.ground.mean() / k.cams.mean(), "bias_cams_minus_ground": (k.cams - k.ground).mean(),
                 "MAE": (k.cams - k.ground).abs().mean(), "pearson_r": k.ground.corr(k.cams),
                 "spearman_r": k.ground.corr(k.cams, method="spearman")})
    ax.scatter(k.cams, k.ground, s=7, alpha=0.5, c=k.index.month, cmap="twilight")
    lim = [0, max(k.max())]; ax.plot(lim, lim, "r--", lw=1)
    ax.set(title=f"{lbl}  r={k.ground.corr(k.cams):.2f}", xlabel="CAMS (Bhayli)", ylabel="Ground (Bapunagar)")
axes.flat[-1].axis("off")
save(fig, "03_cams_vs_ground_scatter.png")
cmp_ = pd.DataFrame(rows).round(3); cmp_.to_csv(TAB / "cams_vs_ground_2026.csv", index=False)
F["cams_vs_ground"] = cmp_.set_index("variable")[["ground_mean", "cams_mean", "pearson_r"]].round(2).to_dict("index")

fig, ax = plt.subplots(figsize=(15, 4.5))
ax.plot(cams.loc["2026-01-15":].index, cams.loc["2026-01-15":, "aqi"], color="#1f77b4", lw=1, label="CAMS AQI at Bhayli (uncalibrated)")
ax.plot(g.index, g.aqi, "k-", lw=1.2, label="Ground AQI, Bapunagar (CPCB)")
ax.set(title="CAMS-derived AQI vs ground truth, 2026", ylabel="AQI"); ax.legend()
save(fig, "04_aqi_cams_vs_ground_timeseries.png")

prom = pd.DataFrame({"ground (Bapunagar)": g.prominent_pollutant.value_counts(),
                     "CPCB bulletin": bul.prominent_pollutant.str.lower().str.replace(".", "_", regex=False).value_counts(),
                     "CAMS 2026": cams.loc["2026"].prominent_pollutant.value_counts()}).fillna(0).astype(int)
prom.to_csv(TAB / "prominent_pollutant_comparison.csv")
F["prominent_pollutant_days"] = prom.to_dict()

mon = pd.DataFrame({"ground_pm10": g.pm10, "cams_pm10": cams.pm10, "ground_pm2_5": g.pm2_5, "cams_pm2_5": cams.pm2_5,
                    "ground_aqi": g.aqi, "cams_aqi": cams.aqi}).loc["2026-02":"2026-11"].resample("MS").mean()
mon.round(1).to_csv(TAB / "monthly_means_2026.csv")
fig, axes = plt.subplots(1, 3, figsize=(17, 4.3))
for ax, p in zip(axes, ["pm10", "pm2_5", "aqi"]):
    ax.plot(mon.index, mon[f"ground_{p}"], "ko-", label="ground"); ax.plot(mon.index, mon[f"cams_{p}"], "s--", color="#1f77b4", label="CAMS")
    ax.set_title(f"Monthly mean {p}, 2026"); ax.legend(); ax.tick_params(axis="x", rotation=45)
save(fig, "05_monthly_cams_vs_ground.png")

# ---------------------------------------------------------------- 4. long-term level check (NAMP)
namp = pd.read_csv(C.TEAM_RAW / "namp_vadodara_annual_2017_2021.csv")
namp_y = namp.groupby(["year", "pollutant"]).annual_avg.mean().unstack().round(1)
namp_y.to_csv(TAB / "namp_annual_city_mean.csv")
lvl = pd.DataFrame({
    "NAMP 2017-21 (manual stations, mean)": namp_y.mean(),
    "CAMS 2023-25 (Bhayli)": cams.loc["2023":"2025", ["pm10", "pm2_5", "no2", "so2"]].mean().rename({"pm2_5": "PM2.5", "pm10": "PM10", "no2": "NO2", "so2": "SO2"}),
    "Ground 2026 (Bapunagar)": g[["pm10", "pm2_5", "no2", "so2"]].mean().rename({"pm2_5": "PM2.5", "pm10": "PM10", "no2": "NO2", "so2": "SO2"}),
}).round(1)
lvl.to_csv(TAB / "long_term_level_check.csv")
F["level_check_ug_m3"] = lvl.to_dict()
fig, ax = plt.subplots(figsize=(9, 4.5)); lvl.plot(kind="bar", ax=ax); ax.set(title="Annual mean levels: NAMP vs CAMS vs ground", ylabel="ug/m3")
ax.tick_params(axis="x", rotation=0); save(fig, "06_long_term_level_check.png")

# ---------------------------------------------------------------- 5. weather point check
tw = pd.read_csv(C.TEAM_RAW / "weather_era5_hourly.csv", parse_dates=["time"]).set_index("time")
td = tw.resample("D").agg({"temperature_2m": "mean", "relative_humidity_2m": "mean", "wind_speed_10m": "mean", "boundary_layer_height": "mean"})
wj = cams[["temp_mean", "rh_mean", "wind_mean"]].join(td).dropna()
F["era5_bhayli_vs_team_citycentre_r"] = {"temp": round(float(wj.temp_mean.corr(wj.temperature_2m)), 3),
                                         "rh": round(float(wj.rh_mean.corr(wj.relative_humidity_2m)), 3),
                                         "wind": round(float(wj.wind_mean.corr(wj.wind_speed_10m)), 3)}
blh = td.boundary_layer_height.reindex(cams.index)
F["blh_corr_with_ground_aqi"] = round(float(g.aqi.corr(blh.reindex(g.index), method="spearman")), 3)
F["blh_corr_with_cams_aqi"] = round(float(cams.aqi.corr(blh, method="spearman")), 3)

(TAB / "key_findings.json").write_text(json.dumps(F, indent=2, default=str), encoding="utf-8")
print(json.dumps(F, indent=2, default=str))
print(cmp_.to_string(index=False)); print(lvl); print(prom)
