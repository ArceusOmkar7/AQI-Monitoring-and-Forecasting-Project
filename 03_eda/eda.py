"""Phase 3: Exploratory Data Analysis.

Datasets covered:
  * CAMS pollutants + CPCB AQI (stage-1 target)         figures 01-08, 12-14
  * ERA5 weather (model features)                        figures 08-10
  * ISRO Bhuvan fire alerts (NRSC)                       figures 11, 16
  * IMD gridded rainfall / temperature (weather check)   figures 15, 17, 18
  * CPCB Bapunagar ground AQI (calibration target)       figures 12, 19, 20
Saves figures to 03_eda/figures and tables to 03_eda/tables.
Run:  python 03_eda/eda.py
"""
import sys, json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from statsmodels.tsa.seasonal import STL

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.aqi import CATEGORY_ORDER
from common.ground import load_daily as load_ground_daily

FIG = C.EDA_DIR / "figures"; FIG.mkdir(exist_ok=True)
TAB = C.EDA_DIR / "tables"; TAB.mkdir(exist_ok=True)
sns.set_theme(style="whitegrid", context="notebook")
CAT_COLORS = {"Good": "#009865", "Satisfactory": "#a3c853", "Moderate": "#fff833",
              "Poor": "#f29c33", "Very Poor": "#e93f33", "Severe": "#af2d24"}
POLS = ["pm2_5", "pm10", "no2", "so2", "o3_8h", "co_8h"]
WX = ["temp_mean", "temp_range", "rh_mean", "dewpoint_mean", "precip_sum", "pressure_mean",
      "cloud_mean", "wind_mean", "wind_max", "radiation_sum"]
findings = {}


def save(fig, name):
    fig.tight_layout(); fig.savefig(FIG / name, dpi=130); plt.close(fig)
    print("saved", name)


df = pd.read_csv(C.PROCESSED / "daily_bhayli.csv", parse_dates=["date"], index_col="date")
df["month"] = df.index.month
df["year"] = df.index.year

# 1 ---------------------------------------------------------------- summary tables
df[POLS + ["aqi"] + WX].describe().T.round(2).to_csv(TAB / "summary_statistics.csv")
df.isna().sum().to_frame("missing_days").to_csv(TAB / "missing_values.csv")

# 2 ---------------------------------------------------------------- AQI time series
fig, ax = plt.subplots(figsize=(14, 5))
lo = 0
for (a, b, name) in [(0, 50, "Good"), (50, 100, "Satisfactory"), (100, 200, "Moderate"),
                     (200, 300, "Poor"), (300, 400, "Very Poor")]:
    ax.axhspan(a, b, color=CAT_COLORS[name], alpha=0.18, label=name)
ax.plot(df.index, df.aqi, color="#333", lw=0.7, label="Daily AQI")
ax.plot(df.index, df.aqi.rolling(30, center=True).mean(), color="#1f4e9a", lw=2, label="30-day mean")
ax.set(title=f"Daily AQI (CPCB NAQI formula) at {C.SITE_NAME} - CAMS model data, uncalibrated (stage-1 target)", ylabel="AQI", ylim=(0, 350))
ax.legend(ncol=7, fontsize=8, loc="upper center")
save(fig, "01_aqi_timeseries.png")

# 3 ---------------------------------------------------------------- pollutant time series
fig, axes = plt.subplots(3, 2, figsize=(14, 9), sharex=True)
units = {"pm2_5": "ug/m3", "pm10": "ug/m3", "no2": "ug/m3", "so2": "ug/m3", "o3_8h": "ug/m3 (8-h max)", "co_8h": "mg/m3 (8-h max)"}
for ax, p in zip(axes.flat, POLS):
    ax.plot(df.index, df[p], lw=0.5, color="#888")
    ax.plot(df.index, df[p].rolling(30, center=True).mean(), lw=1.8, color="#b03a2e")
    ax.set_title(f"{p}  [{units[p]}]")
save(fig, "02_pollutant_timeseries.png")

# 4 ---------------------------------------------------------------- seasonality
fig, axes = plt.subplots(1, 2, figsize=(15, 5))
sns.boxplot(data=df, x="month", y="aqi", ax=axes[0], color="#7fa7d9", fliersize=2)
axes[0].set_title("AQI by month (all years)")
mon = df.groupby("month")[["si_pm2_5", "si_pm10", "si_no2", "si_so2", "si_o3", "si_co"]].mean()
mon.plot(ax=axes[1], marker="o")
axes[1].set_title("Mean sub-index by month"); axes[1].set_ylabel("sub-index")
save(fig, "03_monthly_seasonality.png")
df.groupby("month")[POLS + ["aqi"]].mean().round(1).to_csv(TAB / "monthly_means.csv")

# 5 ---------------------------------------------------------------- prominent pollutant + categories
fig, axes = plt.subplots(1, 2, figsize=(14, 4.5))
pp = pd.crosstab(df.month, df.prominent_pollutant)
pp.plot(kind="bar", stacked=True, ax=axes[0], colormap="tab10")
axes[0].set_title("Prominent pollutant (days) by month - CAMS")
axes[0].legend(title="prominent", loc="upper left", bbox_to_anchor=(1.0, 1.0), fontsize=8)
cats = df.aqi_category.value_counts().reindex(CATEGORY_ORDER).fillna(0)
axes[1].bar(cats.index, cats.values, color=[CAT_COLORS[c] for c in cats.index], edgecolor="k")
axes[1].set_title("Days in each AQI category"); axes[1].tick_params(axis="x", rotation=20)
save(fig, "04_prominent_pollutant_and_categories.png")
findings["prominent_pollutant_days"] = df.prominent_pollutant.value_counts().to_dict()
findings["category_days"] = cats.astype(int).to_dict()

# 6 ---------------------------------------------------------------- year-over-year
yr = df.groupby("year")[POLS + ["aqi"]].mean().round(1)
yr["days"] = df.groupby("year").size()
yr.to_csv(TAB / "annual_means.csv")
fig, ax = plt.subplots(figsize=(11, 4.5))
for y, g in df.groupby("year"):
    ax.plot(g.index.dayofyear, g.aqi.rolling(15, center=True).mean(), label=str(y))
ax.set(title="AQI seasonal cycle by year (15-day mean)", xlabel="day of year", ylabel="AQI"); ax.legend()
save(fig, "05_year_over_year.png")

# 7 ---------------------------------------------------------------- STL decomposition
# Weekly means, period 52 weeks. A daily series with period 365 and only ~4 cycles lets the
# seasonal component absorb day-to-day noise; weekly data with a wide seasonal smoother
# (13) gives a stable annual cycle shared across years.
wk = df.aqi.resample("W").mean().interpolate()
stl = STL(wk, period=52, seasonal=13, robust=True).fit()
fig = stl.plot(); fig.set_size_inches(13, 8)
fig.suptitle("STL decomposition of weekly-mean AQI (period 52 weeks)", y=1.0)
save(fig, "06_stl_decomposition.png")
findings["stl_weekly"] = {
    "seasonal_share_of_variance": round(float(np.var(stl.seasonal) / np.var(wk)), 3),
    "residual_share_of_variance": round(float(np.var(stl.resid) / np.var(wk)), 3),
    "trend_slope_aqi_per_year": round(float(np.polyfit(np.arange(len(stl.trend)) / 52.18, stl.trend, 1)[0]), 2),
}

# 8 ---------------------------------------------------------------- autocorrelation
fig, axes = plt.subplots(1, 2, figsize=(14, 4))
plot_acf(df.aqi, lags=60, ax=axes[0]); plot_pacf(df.aqi, lags=30, ax=axes[1], method="ywm")
axes[0].set_title("ACF of daily AQI"); axes[1].set_title("PACF of daily AQI")
save(fig, "07_acf_pacf.png")
lag_corr = {h: round(float(df.aqi.corr(df.aqi.shift(h))), 3) for h in [1, 2, 3, 5, 7, 10, 15, 20, 30, 60, 365]}
findings["aqi_autocorrelation"] = lag_corr

# 9 ---------------------------------------------------------------- correlations
cols = POLS + ["aqi"] + WX + ["fires_100km"]
corr = df[cols].rename(columns={"fires_100km": "fires_100km (Bhuvan)"}).corr(method="spearman")
fig, ax = plt.subplots(figsize=(12, 10))
sns.heatmap(corr, cmap="RdBu_r", center=0, annot=True, fmt=".2f", annot_kws={"size": 7}, ax=ax)
ax.set_title("Spearman correlation: CAMS pollutants, AQI, ERA5 weather, ISRO Bhuvan fires")
save(fig, "08_correlation_heatmap.png")
corr.round(3).to_csv(TAB / "correlation_matrix_spearman.csv")
findings["spearman_with_aqi"] = corr["aqi"].drop("aqi").round(2).sort_values().to_dict()

# 10 --------------------------------------------------------------- weather vs AQI
fig, axes = plt.subplots(2, 4, figsize=(19, 8.5), constrained_layout=True)
for ax, w in zip(axes.flat, ["temp_mean", "temp_range", "rh_mean", "precip_sum",
                             "wind_mean", "pressure_mean", "radiation_sum", "cloud_mean"]):
    sc = ax.scatter(df[w], df.aqi, s=5, alpha=0.5, c=df.month, cmap="twilight", vmin=1, vmax=12)
    ax.set(xlabel=w, ylabel="AQI")
    if w == "precip_sum":
        ax.set_xscale("symlog", linthresh=1); ax.set_xlabel("precip_sum (mm, symlog scale)")
fig.suptitle("ERA5 weather drivers vs CAMS AQI (colour = month)")
fig.colorbar(sc, ax=axes, label="month", shrink=0.8)
fig.savefig(FIG / "09_weather_vs_aqi.png", dpi=130); plt.close(fig); print("saved 09_weather_vs_aqi.png")

# 11 --------------------------------------------------------------- wind direction
sec = (((df.wind_dir + 22.5) % 360) // 45).astype(int)
names = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
by = df.groupby(sec).agg(pm2_5=("pm2_5", "mean"), aqi=("aqi", "mean"), days=("aqi", "size")).reindex(range(8))
by.index = names; by.round(1).to_csv(TAB / "pollution_by_wind_sector.csv")
fig = plt.figure(figsize=(12, 5))
ax1 = fig.add_subplot(121, projection="polar"); ax2 = fig.add_subplot(122, projection="polar")
th = np.deg2rad(np.arange(0, 360, 45))
for ax, col, ttl in [(ax1, "days", "Wind-direction frequency (days)"), (ax2, "pm2_5", "Mean PM2.5 by wind direction")]:
    ax.bar(th, by[col].fillna(0), width=np.deg2rad(40), color="#4c78a8", alpha=0.8)
    ax.set_theta_zero_location("N"); ax.set_theta_direction(-1)
    ax.set_xticks(th); ax.set_xticklabels(names); ax.set_title(ttl)
save(fig, "10_wind_direction.png")

# 12 --------------------------------------------------------------- fires (biomass/waste burning) - ISRO Bhuvan
fires = pd.read_csv(C.RAW_FIRES / "bhuvan_fires_bhayli100km.csv", parse_dates=["date"])
fires = fires[fires.date >= C.START_DATE]
fire_days = df.fires_100km.notna()
fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))
sc = axes[0].scatter(fires.lon, fires.lat, s=3, c=fires.date.dt.month, cmap="twilight", alpha=0.6)
axes[0].plot(C.LON, C.LAT, "r*", ms=18, label="Bhayli")
for r in C.FIRE_RADII_KM:
    t = np.linspace(0, 2 * np.pi, 200)
    axes[0].plot(C.LON + r / (111.32 * np.cos(np.deg2rad(C.LAT))) * np.cos(t), C.LAT + r / 110.57 * np.sin(t), "k--", lw=0.8)
axes[0].set(title=f"ISRO Bhuvan fire detections {fires.date.min():%Y-%m}..{fires.date.max():%Y-%m} (25 & 100 km rings)", xlabel="lon", ylabel="lat")
axes[0].legend(); plt.colorbar(sc, ax=axes[0], label="month")
dd = df[fire_days]
fm = dd.groupby("month").agg(fires=("fires_100km", "sum"), days=("fires_100km", "size"), pm2_5=("pm2_5", "mean"))
fm["fires_per_month"] = fm.fires / fm.days * 30.4   # normalised for days with Bhuvan data
axes[1].bar(fm.index, fm.fires_per_month, color="#e07b39", label="fires / month (100 km)")
ax2 = axes[1].twinx(); ax2.plot(fm.index, fm.pm2_5, "k-o", label="PM2.5")
axes[1].set(title="Fire activity vs PM2.5 by month", xlabel="month", ylabel="mean fire count per month")
ax2.set_ylabel("PM2.5 ug/m3"); axes[1].legend(loc="upper left"); ax2.legend(loc="upper right")
save(fig, "11_fires.png")
fm.round(1).to_csv(TAB / "fires_by_month.csv")
findings["fire_source"] = "ISRO Bhuvan (NRSC) JPSS-1 VIIRS 375 m"
findings["fire_days_with_data_%"] = round(float(fire_days.mean() * 100), 1)
findings["fires_within_100km_per_year"] = fires.groupby(fires.date.dt.year).size().to_dict()
findings["fires_within_25km_per_year"] = fires[fires.dist_km <= 25].groupby(fires.date.dt.year).size().to_dict()

# 13 --------------------------------------------------------------- Diwali effect
fest = pd.read_csv(C.RAW_CALENDAR / "festivals.csv", parse_dates=["date"])
rows = []
for d in fest.loc[fest.event == "diwali", "date"]:
    for k in range(-10, 11):
        t = d + pd.Timedelta(days=k)
        if t in df.index:
            rows.append({"offset": k, "year": d.year, "pm2_5": df.at[t, "pm2_5"], "aqi": df.at[t, "aqi"]})
dw = pd.DataFrame(rows)
ground = load_ground_daily()
fig, ax = plt.subplots(figsize=(10, 4.5))
sns.lineplot(data=dw, x="offset", y="pm2_5", hue="year", marker="o", ax=ax, palette="tab10")
gd = fest.loc[(fest.event == "diwali") & (fest.date.dt.year == 2026), "date"].iloc[0]
gk = [(k, ground.pm2_5.get(gd + pd.Timedelta(days=k), np.nan)) for k in range(-10, 11)]
ax.plot([k for k, _ in gk], [v for _, v in gk], "k--s", ms=4, label="2026 CPCB ground (Bapunagar)")
ax.axvline(0, color="r", ls="--"); ax.legend(fontsize=8, ncol=2)
ax.set(title="PM2.5 around Diwali (day 0): CAMS by year + CPCB ground 2026", xlabel="days from Diwali", ylabel="PM2.5 ug/m3")
save(fig, "12_diwali_effect.png")
gb = np.nanmean([v for k, v in gk if -10 <= k <= -4]); gp = np.nanmean([v for k, v in gk if 0 <= k <= 2])
findings["diwali_2026_ground_pm25_uplift_pct"] = round(float((gp / gb - 1) * 100), 1)
base = dw[dw.offset.between(-10, -4)].pm2_5.mean(); peak = dw[dw.offset.between(0, 2)].pm2_5.mean()
findings["diwali_pm25_uplift_pct"] = round(float((peak / base - 1) * 100), 1)

# 14 --------------------------------------------------------------- day of week
dow = df.groupby(df.index.dayofweek)[["aqi", "no2", "co_8h"]].mean()
dow.index = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
dow.round(2).to_csv(TAB / "day_of_week_means.csv")
fig, ax = plt.subplots(figsize=(8, 4)); (dow / dow.mean() * 100 - 100).plot(kind="bar", ax=ax)
ax.set(title="Day-of-week deviation from mean (%)", ylabel="%"); save(fig, "13_day_of_week.png")

# 15 --------------------------------------------------------------- predictability vs horizon
fig, ax = plt.subplots(figsize=(9, 4))
hs = range(1, 31)
ax.plot(list(hs), [df.aqi.corr(df.aqi.shift(h)) for h in hs], "o-", label="AQI(t) vs AQI(t-h)")
# leave-one-year-out climatology: each day is compared with the +/-15-day mean of the OTHER years
doy = df.index.dayofyear.values; yrs = df.index.year.values; vals = df.aqi.values
clim = np.array([vals[(yrs != yrs[i]) & (np.minimum(np.abs(doy - doy[i]), 366 - np.abs(doy - doy[i])) <= 15)].mean()
                 for i in range(len(df))])
clim = pd.Series(clim, index=df.index)
ax.axhline(df.aqi.corr(clim), color="g", ls="--", label="day-of-year climatology (other years only)")
ax.set(xlabel="horizon h (days)", ylabel="Pearson r", title="Persistence vs climatology skill")
ax.legend(); save(fig, "14_predictability_horizon.png")
findings["climatology_corr_leave_one_year_out"] = round(float(df.aqi.corr(clim)), 3)
findings["persistence_beats_climatology_up_to_h"] = int(max([h for h in hs if df.aqi.corr(df.aqi.shift(h)) > df.aqi.corr(clim)], default=0))

# 16 --------------------------------------------------------------- weather cross-check vs IMD (official Indian data)
imd = pd.read_csv(C.RAW_IMD / "imd_daily_bhayli.csv", parse_dates=["date"], index_col="date")
# IMD's rainfall for date D is the 24 h ENDING 08:30 IST on D (09:00 D-1 .. 08:00 D in hourly terms).
# Build the same window from ERA5 hourly. (Checked empirically: r = 0.74 with this window vs 0.58
# for the calendar day and 0.51 for the 24 h starting 08:30 on D.)
era_h = pd.concat([pd.read_csv(f, parse_dates=["time"]) for f in sorted(C.RAW_WEATHER.glob("era5_hourly_*.csv"))]).set_index("time")
era_rain_imdday = era_h.precipitation.shift(15).resample("D").sum(min_count=18)
j = pd.DataFrame({"era5_tmax": df.temp_max, "imd_tmax": imd.tmax_c, "era5_tmin": df.temp_min, "imd_tmin": imd.tmin_c,
                  "era5_rain": era_rain_imdday.reindex(df.index), "imd_rain": imd.rain_mm}).dropna()
fig, axes = plt.subplots(1, 3, figsize=(15, 4.3))
xcheck = {}
for ax, (a, b, lbl) in zip(axes, [("era5_tmax", "imd_tmax", "Max temperature (C)"), ("era5_tmin", "imd_tmin", "Min temperature (C)"),
                                  ("era5_rain", "imd_rain", "Daily rainfall (mm, 24 h ending 08:30 IST)")]):
    ax.scatter(j[a], j[b], s=4, alpha=0.4); lim = [min(j[a].min(), j[b].min()), max(j[a].max(), j[b].max())]
    r = j[a].corr(j[b]); bias = (j[a] - j[b]).mean()
    xcheck[b] = {"pearson_r": round(float(r), 3), "mean_bias_era5_minus_imd": round(float(bias), 2), "n_days": len(j)}
    if "rain" in a:
        wet = (j[a] >= 2.5) == (j[b] >= 2.5)
        xcheck[b]["rain_day_agreement_%"] = round(float(wet.mean() * 100), 1)
        xcheck[b]["annual_total_era5_mm"] = round(float(j[a].sum() / (len(j) / 365.25)), 0)
        xcheck[b]["annual_total_imd_mm"] = round(float(j[b].sum() / (len(j) / 365.25)), 0)
    ax.plot(lim, lim, "r--"); ax.set(xlabel=f"ERA5 ({lbl})", ylabel="IMD gridded", title=f"{lbl}: r = {r:.2f}, bias {bias:+.1f}")
save(fig, "15_era5_vs_imd.png")
findings["era5_vs_imd"] = xcheck
yb = j.groupby(j.index.year).mean()
findings["era5_minus_imd_bias_by_year"] = {"tmax": (yb.era5_tmax - yb.imd_tmax).round(2).to_dict(),
                                           "tmin": (yb.era5_tmin - yb.imd_tmin).round(2).to_dict()}


# 17 --------------------------------------------------------------- ISRO Bhuvan data quality (what the fire data can show)
cov = pd.read_csv(C.RAW_FIRES / "bhuvan_daily_coverage.csv", parse_dates=["date"])
cov = cov[cov.date >= "2019-01-01"]
allf = pd.read_csv(C.RAW_FIRES / "bhuvan_fires_bhayli100km.csv", parse_dates=["date"])
allf = allf[allf.date >= "2019-01-01"]
fig, axes = plt.subplots(1, 3, figsize=(18, 4.6))
axes[0].plot(cov.date, cov.india_detections_375m.rolling(30, min_periods=10).mean(), color="#e07b39")
axes[0].set(title="Bhuvan: India-wide fire detections per day (30-day mean)", ylabel="detections / day")
allf["year"] = allf.date.dt.year
sns.boxplot(data=allf, x="year", y="dist_km", ax=axes[1], color="#f2b880", fliersize=1)
axes[1].axhline(25, color="r", ls="--", label="25 km"); axes[1].legend()
axes[1].set(title="Distance of detections from Bhayli (within 100 km)", ylabel="km")
yq = pd.DataFrame({"within_25km": allf[allf.dist_km <= 25].groupby("year").size(),
                   "within_100km": allf.groupby("year").size(),
                   "nearest_km": allf.groupby("year").dist_km.min().round(1),
                   "days_with_data": cov[cov.india_detections_375m > 0].groupby(cov.date.dt.year).size()}).fillna(0)
yq.to_csv(TAB / "bhuvan_yearly_quality.csv")
axes[2].bar(yq.index - 0.2, yq.within_100km, width=0.4, label="within 100 km", color="#e07b39")
ax2 = axes[2].twinx(); ax2.bar(yq.index + 0.2, yq.within_25km, width=0.4, label="within 25 km", color="#7f3c8d")
axes[2].set(title="Detections per year near Bhayli", ylabel="100 km"); ax2.set_ylabel("25 km")
axes[2].legend(loc="upper left"); ax2.legend(loc="upper center")
save(fig, "16_bhuvan_fire_data_quality.png")
findings["bhuvan_quality"] = {"nearest_detection_km_by_year": yq.nearest_km.to_dict(),
                              "within_25km_by_year": yq.within_25km.astype(int).to_dict()}

# 18 --------------------------------------------------------------- IMD vs ERA5: seasonal cycle and yearly bias
jm = j.copy(); jm["month"] = jm.index.month; jm["year"] = jm.index.year
mrain = jm.groupby(["year", "month"])[["era5_rain", "imd_rain"]].sum().groupby("month").mean()
mtemp = jm.groupby("month")[["era5_tmax", "imd_tmax", "era5_tmin", "imd_tmin"]].mean()
mcomp = mrain.join(mtemp).round(2); mcomp.to_csv(TAB / "imd_vs_era5_monthly.csv")
fig, axes = plt.subplots(1, 3, figsize=(18, 4.6))
axes[0].bar(mrain.index - 0.2, mrain.era5_rain, 0.4, label="ERA5"); axes[0].bar(mrain.index + 0.2, mrain.imd_rain, 0.4, label="IMD")
axes[0].set(title="Monthly rainfall (mean of years, mm)", xlabel="month"); axes[0].legend()
for c, st, lab in [("era5_tmax", "r-", "ERA5 Tmax"), ("imd_tmax", "r--", "IMD Tmax"), ("era5_tmin", "b-", "ERA5 Tmin"), ("imd_tmin", "b--", "IMD Tmin")]:
    axes[1].plot(mtemp.index, mtemp[c], st, marker="o", ms=3, label=lab)
axes[1].set(title="Monthly mean max / min temperature (C)", xlabel="month"); axes[1].legend(fontsize=8)
yb2 = jm.groupby("year")[["era5_tmax", "imd_tmax", "era5_tmin", "imd_tmin"]].mean()
axes[2].bar(yb2.index - 0.2, yb2.era5_tmax - yb2.imd_tmax, 0.4, label="Tmax bias", color="#d62728")
axes[2].bar(yb2.index + 0.2, yb2.era5_tmin - yb2.imd_tmin, 0.4, label="Tmin bias", color="#1f77b4")
axes[2].axhline(0, color="k", lw=0.8)
axes[2].set(title="Yearly bias ERA5 - IMD (C); IMD temperature grid 1.0 deg to 2025, 0.5 deg in 2026", xlabel="year")
axes[2].title.set_fontsize(9); axes[2].legend()
save(fig, "17_imd_vs_era5_seasonal.png")

# 19 --------------------------------------------------------------- AQI by IMD rainfall class (washout)
# IMD rain of date D = 24 h ending 08:30 on D, i.e. it fell mostly on D-1 -> assign it to D-1
rain_day = imd.rain_mm.shift(-1)
bins = [-0.01, 0.09, 2.45, 15.55, 64.45, 1e4]
labs = ["no rain (<0.1)", "very light (0.1-2.4)", "light (2.5-15.5)", "moderate (15.6-64.4)", "heavy (>=64.5)"]
rc = pd.cut(rain_day, bins=bins, labels=labs)
rdf = pd.DataFrame({"rain_class": rc, "cams_aqi": df.aqi, "ground_aqi": ground.aqi, "ground_pm2_5": ground.pm2_5}).dropna(subset=["rain_class"])
rdf["rain_class"] = rdf.rain_class.cat.remove_unused_categories()  # e.g. no 'heavy' day at this grid point
rtab = rdf.groupby("rain_class", observed=False).agg(days=("cams_aqi", "count"), cams_aqi_median=("cams_aqi", "median"),
                                                     ground_days=("ground_aqi", "count"), ground_aqi_median=("ground_aqi", "median"),
                                                     ground_pm25_median=("ground_pm2_5", "median")).round(1)
rtab.to_csv(TAB / "aqi_by_imd_rain_class.csv")
fig, axes = plt.subplots(1, 2, figsize=(15, 4.8))
sns.boxplot(data=rdf, x="rain_class", y="cams_aqi", ax=axes[0], color="#7fa7d9", fliersize=1)
axes[0].set(title="CAMS AQI by IMD rainfall class (2022-2026)", xlabel="", ylabel="AQI"); axes[0].tick_params(axis="x", rotation=15)
sns.boxplot(data=rdf.dropna(subset=["ground_aqi"]), x="rain_class", y="ground_aqi", ax=axes[1], color="#9ccc9c", fliersize=1)
axes[1].set(title="CPCB ground AQI by IMD rainfall class (2026)", xlabel="", ylabel="AQI"); axes[1].tick_params(axis="x", rotation=15)
save(fig, "18_aqi_by_imd_rain_class.png")
findings["aqi_by_imd_rain_class"] = rtab.to_dict("index")

# 20 --------------------------------------------------------------- CPCB ground AQI overview (calibration target)
g = ground.dropna(subset=["aqi"]).copy(); g["month"] = g.index.month
fig = plt.figure(figsize=(18, 8.5)); gs = fig.add_gridspec(2, 3)
ax = fig.add_subplot(gs[0, :])
for (a, b_, name) in [(0, 50, "Good"), (50, 100, "Satisfactory"), (100, 200, "Moderate"), (200, 300, "Poor"), (300, 400, "Very Poor")]:
    ax.axhspan(a, b_, color=CAT_COLORS[name], alpha=0.18)
ax.plot(ground.index, ground.aqi, "k.-", lw=0.8, ms=3, label="CPCB ground AQI (Bapunagar)")
cams26 = df.aqi.loc[ground.index.min():]
ax.plot(cams26.index, cams26.values, color="#1f77b4", lw=0.8, alpha=0.7, label="CAMS AQI at Bhayli (uncalibrated)")
ax.set(title="Ground-truth AQI, Vadodara 2026 (CPCB Bapunagar, 9.8 km from Bhayli)", ylabel="AQI", ylim=(0, 350)); ax.legend(fontsize=8)
nmon = g.groupby("month").size()
gm = g[g.month.isin(nmon[nmon >= 5].index)]   # Jan 2026 has only 2 days -> not shown as a box
ax = fig.add_subplot(gs[1, 0]); sns.boxplot(data=gm, x="month", y="aqi", ax=ax, color="#9ccc9c", fliersize=1)
ax.set_title("Ground AQI by month (months with >= 5 days)")
ax = fig.add_subplot(gs[1, 1])
pd.crosstab(g.month, g.prominent_pollutant).plot(kind="bar", stacked=True, ax=ax, colormap="Set2")
ax.set_title("Ground prominent pollutant (days) by month"); ax.legend(fontsize=8)
ax = fig.add_subplot(gs[1, 2])
both = pd.DataFrame({"ground": g.aqi_category, "cams": df.aqi_category.reindex(g.index)})
cc = pd.DataFrame({"CPCB ground": both.ground.value_counts(), "CAMS same days": both.cams.value_counts()}).reindex(CATEGORY_ORDER).fillna(0)
cc.plot(kind="bar", ax=ax, color=["#2ca02c", "#1f77b4"]); ax.set_title("AQI category days (same 2026 days)"); ax.tick_params(axis="x", rotation=20)
save(fig, "19_ground_aqi_overview.png")
g.groupby("month")[["aqi", "pm10", "pm2_5", "co_8h"]].mean().round(1).to_csv(TAB / "ground_monthly_means.csv")
findings["ground_category_days_vs_cams"] = cc.astype(int).to_dict()

# 21 --------------------------------------------------------------- what drives GROUND AQI (vs CAMS) on the same days
wxj = df[["temp_mean", "temp_range", "rh_mean", "precip_sum", "wind_mean", "pressure_mean", "radiation_sum", "cloud_mean"]].join(
      pd.DataFrame({"imd_rain": rain_day, "imd_tmax": imd.tmax_c, "imd_tmin": imd.tmin_c}))
gj = wxj.join(pd.DataFrame({"ground_aqi": ground.aqi, "ground_pm2_5": ground.pm2_5, "cams_aqi": df.aqi})).dropna(subset=["ground_aqi"])
gc = pd.DataFrame({t: gj.drop(columns=["ground_aqi", "ground_pm2_5", "cams_aqi"]).corrwith(gj[t], method="spearman")
                   for t in ["ground_aqi", "ground_pm2_5", "cams_aqi"]}).round(2)
gc.to_csv(TAB / "ground_vs_weather_spearman.csv")
fig, ax = plt.subplots(figsize=(12, 4.8))
gc.plot(kind="bar", ax=ax, color=["#2ca02c", "#98df8a", "#1f77b4"]); ax.axhline(0, color="k", lw=0.8)
ax.set(title=f"Spearman correlation with weather on the same 2026 days (n = {len(gj)}): ground AQI vs ground PM2.5 vs CAMS AQI", ylabel="Spearman r")
ax.tick_params(axis="x", rotation=30); save(fig, "20_ground_aqi_vs_weather.png")
findings["ground_vs_weather_spearman"] = gc.to_dict()

live = C.RAW_GROUND_LIVE / "vadodara_snapshots.csv"
findings["cpcb_live_feed_snapshots"] = int(pd.read_csv(live).last_update.nunique()) if live.exists() else 0

(TAB / "key_findings.json").write_text(json.dumps(findings, indent=2, default=str), encoding="utf-8")
print(json.dumps(findings, indent=2, default=str))
