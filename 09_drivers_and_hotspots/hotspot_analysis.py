"""Phase 9a: evidence on pollution SOURCES around Bhayli, for the Environmental
Remedy Recommendation Module.

Uses the team data pack + the user's GujRERA file + our ground data:
  1. Construction   : GujRERA projects (user file: area names; team file: PIN + dates)
  2. Ground signature: PM10/PM2.5 ratio, prominent pollutant, diurnal profiles (Bapunagar)
  3. Traffic        : Vahan new registrations (Vadodara RTO GJ6) by fuel
  4. Roads/industry : OpenStreetMap roads & industrial areas near Bhayli
  5. Land cover     : Dynamic World built/tree/crop shares, Sentinel-2 NDVI, VIIRS night lights
  6. Burning        : ISRO Bhuvan (NRSC) fire detections within 10 / 25 km of Bhayli, 2019-2026
  7. Govt works     : VMC awarded tenders
Outputs: figures/, tables/, tables/source_evidence_summary.csv
"""
import sys, json, re
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.ground import load_hourly, load_daily

FIG = C.DRIVERS_DIR / "figures"; FIG.mkdir(exist_ok=True)
TAB = C.DRIVERS_DIR / "tables"; TAB.mkdir(exist_ok=True)
sns.set_theme(style="whitegrid")
E = {}  # evidence


def save(fig, name):
    fig.tight_layout(); fig.savefig(FIG / name, dpi=130); plt.close(fig); print("saved", name)


def hav(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    return 6371 * 2 * np.arcsin(np.sqrt(np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2))


# ================================================================ 1. construction
u = pd.read_csv(C.TEAM_RERA_FILE)
u["is_bhayli"] = (u["Area"].str.contains("Bhayli|Bhayali|Bhaili", case=False, na=False) |
                  u["Address"].str.contains("Bhayli|Bhayali|Bhaili", case=False, na=False))
u["work_started"] = pd.to_datetime(u["Work Started"], format="%b %Y", errors="coerce")
u["possession"] = pd.to_datetime(u["Possession"], format="%b %Y", errors="coerce")
u["approved"] = pd.to_datetime(u["RERA Approved Date"], format="%d %b %Y", errors="coerce")
area = u["Area"].dropna().value_counts()
area.head(25).to_csv(TAB / "rera_projects_by_area_user_file.csv")
E["rera_user_file"] = {"projects": len(u), "approved_range": [str(u.approved.min().date()), str(u.approved.max().date())],
                       "bhayli_projects": int(u.is_bhayli.sum()), "bhayli_rank_by_area": int(list(area.index).index("Bhayli") + 1),
                       "bhayli_share_%": round(100 * u.is_bhayli.mean(), 1), "projects_without_area": int(u["Area"].isna().sum()),
                       "bhayli_property_types": u[u.is_bhayli]["Property Type"].value_counts().to_dict()}
fig, ax = plt.subplots(1, 2, figsize=(16, 6))
top = area.head(20)[::-1]
ax[0].barh(top.index, top.values, color=["#d62728" if a == "Bhayli" else "#7f7f7f" for a in top.index])
ax[0].set(title=f"GujRERA projects by area (user file, n={len(u)})", xlabel="projects")
b = u[u.is_bhayli]
q = b.groupby(b.work_started.dt.to_period("Q")).size()
q.index = q.index.astype(str)
ax[1].bar(q.index, q.values, color="#d62728"); ax[1].tick_params(axis="x", rotation=60)
ax[1].set(title="Bhayli: projects by quarter construction started", ylabel="projects")
save(fig, "01_construction_by_area_and_bhayli_pipeline.png")

g = pd.read_csv(C.TEAM_RAW / "gujrera_vadodara_projects.csv")
months = pd.period_range("2017-01", "2026-12", freq="M")
mi = months.year * 100 + months.month
act_all = np.array([((g.start_ym <= m) & (g.end_ym >= m)).sum() for m in mi])
gb = g[g.pincode == C.BHAYLI_PINCODE]
act_b = np.array([((gb.start_ym <= m) & (gb.end_ym >= m)).sum() for m in mi])
act = pd.DataFrame({"active_city": act_all, "active_bhayli_391410": act_b}, index=months.to_timestamp())
act["bhayli_share_%"] = (100 * act.active_bhayli_391410 / act.active_city).round(1)
act.to_csv(TAB / "active_rera_projects_monthly.csv")
top_pins = g.pincode.value_counts().head(10)
E["gujrera_team_file"] = {"projects": len(g), "pin_391410_projects": int((g.pincode == C.BHAYLI_PINCODE).sum()),
                          "pin_391410_rank": int(list(top_pins.index).index(C.BHAYLI_PINCODE) + 1),
                          "active_bhayli_2017_01": int(act.active_bhayli_391410.iloc[0]),
                          "active_bhayli_2026_12": int(act.active_bhayli_391410.iloc[-1]),
                          "bhayli_share_of_city_active_2026_%": float(act["bhayli_share_%"].iloc[-1])}
fig, ax = plt.subplots(figsize=(12, 4.5)); ax2 = ax.twinx()
ax.plot(act.index, act.active_bhayli_391410, "r-", lw=2, label="active projects, Bhayli (PIN 391410)")
ax2.plot(act.index, act.active_city, "k--", lw=1, label="active projects, all Vadodara")
ax.set(title="Active GujRERA construction projects per month", ylabel="Bhayli"); ax2.set_ylabel("city")
ax.legend(loc="upper left"); ax2.legend(loc="lower right"); save(fig, "02_active_construction_bhayli_vs_city.png")

# ================================================================ 2. ground pollutant signature
gd = load_daily(); gh = load_hourly()
gd["pm_ratio"] = gd.pm10 / gd.pm2_5
mon = gd.groupby(gd.index.month).agg(pm10=("pm10", "mean"), pm2_5=("pm2_5", "mean"), pm_ratio=("pm_ratio", "median"),
                                     co_8h=("co_8h", "mean"), aqi=("aqi", "mean"))
mon.round(2).to_csv(TAB / "ground_monthly_signature.csv")
E["ground_signature"] = {"median_pm10_to_pm25_ratio": round(float(gd.pm_ratio.median()), 2),
                         "prominent_pollutant_days": gd.prominent_pollutant.value_counts().to_dict(),
                         "days_pm10_above_naaqs_100": int((gd.pm10 > 100).sum()), "days_pm25_above_naaqs_60": int((gd.pm2_5 > 60).sum()),
                         "days_with_pm10": int(gd.pm10.notna().sum())}
diur = gh.groupby(gh.index.hour)[["pm10", "pm2_5", "co", "no2"]].mean()
diur.round(2).to_csv(TAB / "ground_diurnal_profile.csv")
E["ground_signature"]["pm10_peak_hours"] = [int(x) for x in diur.pm10.nlargest(3).index]
E["ground_signature"]["no2_peak_hours"] = [int(x) for x in diur.no2.nlargest(3).index]
fig, ax = plt.subplots(1, 2, figsize=(15, 4.5))
(diur / diur.mean()).plot(ax=ax[0], marker=".")
ax[0].set(title="Diurnal profile at Bapunagar (normalised to daily mean)", xlabel="hour (IST)", ylabel="relative level")
ax[1].bar(mon.index, mon.pm_ratio, color="#8c564b"); ax[1].axhline(2, color="k", ls="--", lw=1)
ax[1].set(title="PM10 / PM2.5 ratio by month (>2 = coarse dust dominates)", xlabel="month")
save(fig, "03_ground_pollutant_signature.png")

# ================================================================ 3. vehicles
v = pd.read_csv(C.TEAM_RAW / "vahan_vadodara_rto_monthly_2017_2026.csv", parse_dates=["date"])
fuel = v[v.dimension == "fuel"].copy()


def fuel_group(t):
    # Vahan renamed classes in 2024-25 (e.g. "Pure EV", "Petrol(E20)"), so group by keywords
    t = str(t)
    if t in ("Electric(BOV)", "Pure EV"): return "Electric"
    if "Hybrid" in t and "CNG" not in t: return "Hybrid"
    if "CNG" in t: return "CNG"
    if t.startswith("Diesel"): return "Diesel"
    if t.startswith("Petrol"): return "Petrol"
    return "Other"


fuel["fuel_group"] = fuel.registration_type.map(fuel_group)
yr = fuel.pivot_table(index=fuel.date.dt.year, columns="fuel_group", values="registrations", aggfunc="sum").fillna(0)
nmon = fuel.groupby(fuel.date.dt.year).date.nunique()
yr_annual = yr.div(nmon, axis=0) * 12
yr_annual.round(0).to_csv(TAB / "vehicle_registrations_by_fuel_annualised.csv")
share = (yr.div(yr.sum(axis=1), axis=0) * 100).round(1)
share.to_csv(TAB / "vehicle_fuel_share_pct.csv")
E["vehicles"] = {"annualised_total_2017": int(yr_annual.loc[2017].sum()), "annualised_total_2025": int(yr_annual.loc[2025].sum()),
                 "ev_share_2019_%": float(share.loc[2019].get("Electric", 0)), "ev_share_2022_%": float(share.loc[2022].get("Electric", 0)),
                 "ev_share_2025_%": float(share.loc[2025].get("Electric", 0)), "ev_share_2026_%": float(share.loc[2026].get("Electric", 0)),
                 "diesel_share_2017_%": float(share.loc[2017].get("Diesel", 0)), "diesel_share_2026_%": float(share.loc[2026].get("Diesel", 0)),
                 "months_2026": int(nmon.loc[2026])}
fig, ax = plt.subplots(1, 2, figsize=(15, 4.5))
yr_annual.plot(kind="bar", stacked=True, ax=ax[0], colormap="tab10"); ax[0].set(title="New vehicle registrations, Vadodara RTO (annualised; 2026 = Jan-Sep x 12/9)", xlabel="")
ax[0].legend(title="fuel", loc="upper left", bbox_to_anchor=(1.0, 1.0), fontsize=8)
share[["Electric", "CNG", "Diesel"]].plot(ax=ax[1], marker="o"); ax[1].set(title="Fuel share of new registrations (%)", xlabel="")
save(fig, "04_vehicle_registrations.png")

# ================================================================ 4. roads & industry around Bhayli
gj = json.loads((C.TEAM_PACK / "spatial" / "vadodara_osm_roads_industrial.geojson").read_text(encoding="utf-8"))
seg_rows, ind = [], []
for f in gj["features"]:
    geom, prop = f["geometry"], f["properties"]
    if geom["type"] == "LineString":
        c = np.array(geom["coordinates"])
        if len(c) < 2: continue
        mid_lat, mid_lon = (c[:-1, 1] + c[1:, 1]) / 2, (c[:-1, 0] + c[1:, 0]) / 2
        seg_rows.append(pd.DataFrame({"highway": prop.get("highway"), "km": hav(c[:-1, 1], c[:-1, 0], c[1:, 1], c[1:, 0]),
                                      "dist": hav(C.LAT, C.LON, mid_lat, mid_lon)}))
    elif geom["type"] == "Polygon":
        ring = np.array(geom["coordinates"][0])
        ind.append({"name": prop.get("name"), "lat": ring[:, 1].mean(), "lon": ring[:, 0].mean(),
                    "dist_km": float(hav(C.LAT, C.LON, ring[:, 1].mean(), ring[:, 0].mean()))})
seg = pd.concat(seg_rows, ignore_index=True)
major = ["motorway", "trunk", "primary", "secondary"]
box_km2 = hav(22.15, 73.05, 22.15, 73.32) * hav(22.15, 73.05, 22.45, 73.05)
dens = {}
for r in [3, 5]:
    s = seg[seg.dist <= r]
    area_km2 = np.pi * r ** 2
    dens[f"within_{r}km"] = {"major_road_km_per_km2": round(s[s.highway.isin(major)].km.sum() / area_km2, 2),
                             "all_road_km_per_km2": round(s.km.sum() / area_km2, 2),
                             "construction_road_km": round(s[s.highway == "construction"].km.sum(), 2)}
dens["city_box_average"] = {"major_road_km_per_km2": round(seg[seg.highway.isin(major)].km.sum() / box_km2, 2),
                            "all_road_km_per_km2": round(seg.km.sum() / box_km2, 2)}
indf = pd.DataFrame(ind).sort_values("dist_km")
indf.round(3).to_csv(TAB / "industrial_areas_by_distance.csv", index=False)
E["roads_industry"] = {"road_density": dens, "industrial_polygons_within_5km": int((indf.dist_km <= 5).sum()),
                       "industrial_polygons_within_10km": int((indf.dist_km <= 10).sum()),
                       "nearest_industrial_km": round(float(indf.dist_km.min()), 2),
                       "nearest_named_industrial": indf.dropna(subset=["name"]).head(5)[["name", "dist_km"]].round(1).values.tolist()}
fig, ax = plt.subplots(figsize=(8, 8))
s = seg[seg.dist <= 15]
for hw, col, lw in [("residential", "#cccccc", 0.3), ("tertiary", "#999999", 0.6), ("secondary", "#555555", 1), ("primary", "#d62728", 1.4),
                    ("trunk", "#9467bd", 1.6), ("motorway", "#1f77b4", 1.8)]:
    pass
# plot raw linestrings (subset) for a readable map
for f in gj["features"]:
    gm, pr = f["geometry"], f["properties"]
    if gm["type"] == "LineString" and pr.get("highway") in ("motorway", "trunk", "primary", "secondary", "construction"):
        c = np.array(gm["coordinates"])
        if hav(C.LAT, C.LON, c[:, 1].mean(), c[:, 0].mean()) <= 15:
            ax.plot(c[:, 0], c[:, 1], color={"construction": "#ff7f0e", "secondary": "#888", "primary": "#d62728"}.get(pr["highway"], "#1f77b4"), lw=0.8)
near_i = indf[indf.dist_km <= 15]
ax.scatter(near_i.lon, near_i.lat, marker="s", s=40, color="#8c564b", label="industrial area (OSM)")
ax.plot(C.LON, C.LAT, "k*", ms=20, label="Bhayli"); ax.plot(73.216285, 22.320153, "g^", ms=12, label="CPCB Bapunagar station")
for r in [3, 5, 10]:
    t = np.linspace(0, 2 * np.pi, 200)
    ax.plot(C.LON + r / (111.32 * np.cos(np.deg2rad(C.LAT))) * np.cos(t), C.LAT + r / 110.57 * np.sin(t), "k:", lw=0.7)
ax.set(title="Major roads (red primary, blue motorway/trunk, orange under construction) and industry", xlabel="lon", ylabel="lat")
ax.legend(loc="lower left", fontsize=8); ax.set_aspect(1 / np.cos(np.deg2rad(C.LAT))); save(fig, "05_roads_industry_map.png")

# ================================================================ 5. land cover / greenery
dw = pd.read_csv(C.TEAM_RAW / "earth_engine" / "dynamic_world_yearly_shares.csv").set_index("year")
nl = pd.read_csv(C.TEAM_RAW / "earth_engine" / "ndvi_nightlights_monthly.csv")
nl["month"] = pd.to_datetime(nl["month"]); nl = nl.set_index("month")
dry = nl[nl.index.month.isin([11, 12, 1, 2, 3])]  # cloud-free season for a fair year-to-year NDVI comparison
ndvi_dry = dry.s2_ndvi_mean.groupby(dry.index.year).mean()
lights = nl.viirs_nightlight_radiance.groupby(nl.index.year).mean()
E["land_cover"] = {"built_share_2017_%": round(100 * dw.dw_built_share.loc[2017], 1), "built_share_2026_%": round(100 * dw.dw_built_share.iloc[-1], 1),
                   "tree_share_2017_%": round(100 * dw.dw_trees_share.loc[2017], 1), "tree_share_2026_%": round(100 * dw.dw_trees_share.iloc[-1], 1),
                   "crop_share_2017_%": round(100 * dw.dw_crops_share.loc[2017], 1), "crop_share_2026_%": round(100 * dw.dw_crops_share.iloc[-1], 1),
                   "dry_season_ndvi_by_year": ndvi_dry.round(3).to_dict(), "nightlight_2017": round(float(lights.loc[2017]), 2),
                   "nightlight_2025": round(float(lights.loc[2025]), 2)}
pd.DataFrame({"ndvi_dry_season": ndvi_dry, "nightlights": lights}).round(3).to_csv(TAB / "ndvi_nightlights_yearly.csv")
(dw * 100).round(2).to_csv(TAB / "dynamic_world_shares_pct.csv")
fig, ax = plt.subplots(1, 3, figsize=(18, 4.5))
(dw[["dw_built_share", "dw_trees_share", "dw_crops_share"]] * 100).plot(ax=ax[0], marker="o"); ax[0].set(title="Land cover, Vadodara box (Dynamic World, %)")
ax[1].plot(nl.index, nl.s2_ndvi_mean, color="#2ca02c", lw=0.8); ax[1].plot(pd.to_datetime([f"{y}-01-15" for y in ndvi_dry.index]), ndvi_dry.values, "ko-", label="Nov-Mar mean")
ax[1].set(title="Sentinel-2 NDVI (green cover)"); ax[1].legend()
ax[2].plot(lights.index, lights.values, "o-", color="#ff7f0e"); ax[2].set(title="VIIRS night-light radiance (urban activity)")
save(fig, "06_land_cover_ndvi_nightlights.png")

# ================================================================ 6. burning (ISRO Bhuvan, JPSS-1 VIIRS 375 m)
fr = pd.read_csv(C.RAW_FIRES / "bhuvan_fires_bhayli100km.csv", parse_dates=["date"])
cv = pd.read_csv(C.RAW_FIRES / "bhuvan_daily_coverage.csv", parse_dates=["date"])
cv = cv[cv.india_detections_375m > 0]
first_full = cv.date.dt.year.value_counts().sort_index()
years = [y for y, n in first_full.items() if n >= 330 or y == pd.Timestamp.today().year]  # (near-)complete years
yr_f = pd.DataFrame({f"fires_within_{r}km": fr[fr.dist_km <= r].groupby(fr.date.dt.year).size() for r in [10, 25, 100]}).reindex(years).fillna(0).astype(int)
yr_f["days_with_data"] = first_full.reindex(years).values
yr_f.to_csv(TAB / "fires_near_bhayli_by_year.csv")
f100 = fr[fr.date.dt.year.isin(years)]
mf = (f100.groupby(f100.date.dt.month).size() / len(years)).reindex(range(1, 13), fill_value=0)
E["burning"] = {"source": "ISRO Bhuvan (NRSC) Disaster Services, JPSS-1 VIIRS 375 m",
                "years_used": years, "fires_100km_by_year": yr_f.fires_within_100km.to_dict(),
                "fires_25km_by_year": yr_f.fires_within_25km.to_dict(), "fires_10km_by_year": yr_f.fires_within_10km.to_dict(),
                "peak_months_100km": [int(x) for x in mf.nlargest(3).index],
                "caveat": "forest-fire product: ~no detections within 25 km before 2025; local burning not measurable"}
fig, ax = plt.subplots(1, 2, figsize=(15, 4.6))
ax[0].bar(yr_f.index, yr_f.fires_within_100km, color="#e07b39", label="within 100 km")
a2 = ax[0].twinx(); a2.plot(yr_f.index, yr_f.fires_within_25km, "o-", color="#7f3c8d", label="within 25 km")
ax[0].axvspan(2024.5, max(years) + 0.5, color="grey", alpha=0.12)
ax[0].text(2024.6, ax[0].get_ylim()[1] * 0.92, "product includes\nnon-forest fires", fontsize=8)
ax[0].set(title="ISRO Bhuvan fire detections per year near Bhayli", ylabel="within 100 km"); a2.set_ylabel("within 25 km")
ax[0].legend(loc="upper left"); a2.legend(loc="center left")
ax[1].bar(mf.index, mf.values, color="#e07b39")
ax[1].set(title=f"Mean fires per month within 100 km ({min(years)}-{max(years)})", xlabel="month", ylabel="detections / month")
save(fig, "07_fires_near_bhayli.png")

# ================================================================ 7. VMC tenders
t = pd.read_csv(C.TEAM_RAW / "vmc_awarded_tenders.csv")
tc = t.pivot_table(index="financial_year", columns="category", values="tender_id", aggfunc="count").fillna(0).astype(int)
tc.to_csv(TAB / "vmc_tenders_by_year_category.csv")
E["tenders"] = {"total": len(t), "by_category": t.category.value_counts().to_dict(), "by_zone": t.zones.fillna("unknown").value_counts().to_dict(),
                "mentions_bhayli": int(t.title.str.contains("Bhayli|Bhayali", case=False, na=False).sum() +
                                       t.places_mentioned.fillna("").str.contains("Bhayli|Bhayali", case=False).sum())}
fig, ax = plt.subplots(figsize=(10, 4.3)); tc.plot(kind="bar", stacked=True, ax=ax, colormap="tab10")
ax.set(title="VMC awarded tenders by financial year and category (nProcure)"); save(fig, "08_vmc_tenders.png")

(TAB / "evidence.json").write_text(json.dumps(E, indent=2, default=str), encoding="utf-8")
print(json.dumps(E, indent=2, default=str))
