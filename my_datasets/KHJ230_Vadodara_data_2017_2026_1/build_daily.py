"""Build one daily Vadodara table (2017-01-01 to 2026-12-12) from the raw files."""
import json, sys
import numpy as np
import pandas as pd
import holidays

R = sys.argv[1]          # raw folder
O = sys.argv[2]          # output folder
days = pd.date_range('2017-01-01', '2026-12-12', freq='D')
df = pd.DataFrame(index=days); df.index.name = 'date'

# --- Weather (ERA5, hourly, IST) ---
w = pd.DataFrame(json.load(open(f'{R}/weather_era5_hourly.json'))['hourly'])
w['time'] = pd.to_datetime(w['time']); w = w.set_index('time')
d = w.resample('D')
wd = pd.DataFrame({
    'temp_mean_c': d.temperature_2m.mean(), 'temp_max_c': d.temperature_2m.max(), 'temp_min_c': d.temperature_2m.min(),
    'rh_mean_pct': d.relative_humidity_2m.mean(), 'dewpoint_mean_c': d.dew_point_2m.mean(),
    'rain_mm': d.precipitation.sum(min_count=20), 'pressure_mean_hpa': d.surface_pressure.mean(),
    'cloud_mean_pct': d.cloud_cover.mean(), 'wind_mean_kmh': d.wind_speed_10m.mean(), 'wind_max_kmh': d.wind_speed_10m.max(),
    'gust_max_kmh': d.wind_gusts_10m.max(), 'solar_mean_wm2': d.shortwave_radiation.mean(),
    'blh_mean_m': d.boundary_layer_height.mean(), 'blh_min_m': d.boundary_layer_height.min(), 'blh_max_m': d.boundary_layer_height.max(),
})
rad = np.deg2rad(w.wind_direction_10m)
u = (-w.wind_speed_10m * np.sin(rad)).resample('D').mean(); v = (-w.wind_speed_10m * np.cos(rad)).resample('D').mean()
wd['wind_u_kmh'], wd['wind_v_kmh'] = u, v
wd['wind_dir_mean_deg'] = (np.rad2deg(np.arctan2(-u, -v)) + 360) % 360
df = df.join(wd)

# --- CAMS model air quality (Open-Meteo, from Aug 2022) ---
c = pd.DataFrame(json.load(open(f'{R}/cams_aq_hourly.json'))['hourly'])
c['time'] = pd.to_datetime(c['time']); c = c.set_index('time').drop(columns=['ammonia'], errors='ignore')
c = c.resample('D').mean(); c.columns = ['cams_' + x for x in c.columns]
df = df.join(c)

# --- MERRA-2 aerosol optical depth (NASA POWER) ---
a = pd.read_csv(f'{R}/power_aod_daily.csv', index_col=0, parse_dates=True)
df = df.join(a.rename(columns={'AOD_55': 'merra2_aod_550', 'AOD_84': 'merra2_aod_840'})[['merra2_aod_550', 'merra2_aod_840']])

# --- Ground AQI ---
n = pd.read_csv(f'{R}/cpcb_nandesari_hourly_aqi.csv', parse_dates=['datetime']).set_index('datetime').aqi
nd = n.resample('D').agg(['mean', 'max', 'count'])
df['nandesari_hourly_aqi_mean'] = nd['mean'].where(nd['count'] >= 16)
df['nandesari_hourly_aqi_max'] = nd['max'].where(nd['count'] >= 16)
b = pd.read_csv(f'{R}/cpcb_daily_bulletin_gujarat_nearby.csv', parse_dates=['date'])
for city in ['Vadodara', 'Nandesari', 'Ahmedabad', 'Ankleshwar']:
    s = b[b.city == city].drop_duplicates('date').set_index('date')
    key = city.lower()
    df[f'{key}_bulletin_aqi'] = s.aqi
    df[f'{key}_bulletin_prominent'] = s.prominent_pollutant
df['vadodara_bulletin_stations'] = b[b.city == 'Vadodara'].drop_duplicates('date').set_index('date').no_stations


# --- Station pollutants from OpenAQ archive (CPCB stations) ---
for name, pre in [('bapunagar_openaq', 'bapunagar'), ('nandesari_openaq', 'nandesari')]:
    st_d = pd.read_csv(f'{O}/raw_sources/{name}_daily.csv', parse_dates=['date'], index_col='date')
    keep = [c for c in st_d.columns if c.endswith('_24h') or c.startswith('co_') or c.startswith('o3_') or c.startswith('aqi_')]
    df = df.join(st_d[keep].add_prefix(pre + '_'))

# --- Fires (FIRMS, 21.8-22.8N, 72.7-73.7E) ---
import glob
f = pd.concat([pd.read_csv(x) for x in glob.glob(f'{R}/firms/*.csv')], ignore_index=True)
f['acq_date'] = pd.to_datetime(f.acq_date)
lat0, lon0 = 22.3072, 73.1812
f['dist_km'] = np.hypot((f.latitude - lat0) * 111.32, (f.longitude - lon0) * 111.32 * np.cos(np.deg2rad(lat0)))
viirs = f[f.sensor == 'viirs-snpp']
df['fires_viirs_100km_box'] = viirs.groupby('acq_date').size().reindex(days)
df['fires_viirs_25km'] = viirs[viirs.dist_km <= 25].groupby('acq_date').size().reindex(days)
df['fires_viirs_frp_sum'] = viirs.groupby('acq_date').frp.sum().reindex(days)
df.loc[:'2025-12-31', ['fires_viirs_100km_box', 'fires_viirs_25km', 'fires_viirs_frp_sum']] = \
    df.loc[:'2025-12-31', ['fires_viirs_100km_box', 'fires_viirs_25km', 'fires_viirs_frp_sum']].fillna(0)

# --- Vehicles (Vahan, Vadodara RTO GJ6, monthly from 2022) ---
vh = pd.read_csv(f'{R}/vahan/vahan_vadodara_rto_monthly_2017_2026.csv', parse_dates=['date'])
vh['month'] = vh.date.dt.to_period('M')
def pick(dim, pred):
    s = vh[(vh.dimension == dim) & pred(vh.registration_type)].groupby('month').registrations.sum()
    return s
monthly = pd.DataFrame({
    'veh_new_regs_total': vh[vh.dimension == 'norm'].groupby('month').registrations.sum(),
    'veh_new_regs_bs6': pick('norm', lambda t: t.str.contains('Stage VI', na=False)),
    'veh_new_regs_diesel': pick('fuel', lambda t: t.str.contains('DIESEL', case=False, na=False)),
    'veh_new_regs_petrol': pick('fuel', lambda t: t.str.startswith('Petrol', na=False) & ~t.str.contains('CNG|Hybrid', na=False)),
    'veh_new_regs_ev': pick('fuel', lambda t: t.str.contains('Electric|Pure EV', na=False)),
    'veh_new_regs_cng': pick('fuel', lambda t: t.str.contains('CNG', case=False, na=False)),
})
mi = df.index.to_period('M')
for col in monthly.columns:
    df[col + '_month'] = monthly[col].reindex(mi).values

# --- GujRERA projects active / starting ---
g = pd.read_csv(f'{R}/gujrera/gujrera_vadodara_projects.csv', dtype=str)
g['start'] = pd.to_datetime(g.start_ym, format='%Y%m', errors='coerce')
g['end'] = pd.to_datetime(g.end_ym, format='%Y%m', errors='coerce') + pd.offsets.MonthEnd(0)
g = g.dropna(subset=['start', 'end'])
vmc = g.local_body == 'Vadodara Municipal Corporation'
starts = np.searchsorted(np.sort(g.start.values), days.values, side='right')
ends = np.searchsorted(np.sort(g.end.values), days.values, side='left')
df['rera_active_projects'] = starts - ends
s2 = np.searchsorted(np.sort(g[vmc].start.values), days.values, side='right')
e2 = np.searchsorted(np.sort(g[vmc].end.values), days.values, side='left')
df['rera_active_projects_vmc_tagged'] = s2 - e2
df['rera_new_projects_month'] = g.groupby(g.start.dt.to_period('M')).size().reindex(mi).fillna(0).values


# --- VMC awarded tenders (nProcure), counted per financial year (Apr-Mar) ---
tn = pd.read_csv(f'{O}/raw_sources/vmc_awarded_tenders.csv')
fy = pd.Series([f'{y}-{str(y+1)[2:]}' if m >= 4 else f'{y-1}-{str(y)[2:]}' for y, m in zip(df.index.year, df.index.month)], index=df.index)
for cat, name in [(None, 'tenders_fy_total'), ('water', 'tenders_fy_water'), ('drainage', 'tenders_fy_drainage'), ('road', 'tenders_fy_road'), ('building', 'tenders_fy_building')]:
    sub_t = tn if cat is None else tn[tn.category == cat]
    cnt = sub_t.groupby('financial_year').size()
    df[name] = fy.map(cnt).where(fy.isin(tn.financial_year.dropna().unique()))
    if cat is not None: df[name] = df[name].fillna(0).where(fy.isin(tn.financial_year.dropna().unique()))

# --- Population (WorldPop 1 km, city box; 2017-2020 only) ---
st = json.load(open(f'{O}/spatial/static_layers_summary.json'))
pop = pd.Series({y: st[f'population_{y}'] for y in range(2017, 2021)})
df['population_worldpop_box'] = df.index.year.map(pop)
slope = np.polyfit(pop.index, pop.values, 1)
df['population_trend_est'] = np.polyval(slope, df.index.year + (df.index.dayofyear - 1) / 365.25)


# --- Earth Engine layers (Sentinel-5P, MODIS MAIAC, FIRMS, Dynamic World, Sentinel-2 NDVI, VIIRS night lights) ---
import os
G = f'{R}/gee'
sat = f'{G}/satellite_daily.csv'
if os.path.exists(sat):
    df = df.join(pd.read_csv(sat, parse_dates=['date'], index_col='date'))
fe = pd.read_csv(f'{G}/firms_ee_daily_2017_2026.csv', parse_dates=['date'], index_col='date')
df = df.join(fe)
dwy = pd.read_csv(f'{G}/dynamic_world_yearly_shares.csv').set_index('year')
for c in ['dw_built_share', 'dw_trees_share', 'dw_crops_share', 'dw_bare_share', 'dw_water_share', 'dw_grass_share']:
    df[c] = df.index.year.map(dwy[c])
nm = pd.read_csv(f'{G}/ndvi_nightlights_monthly.csv').set_index('month')
ym = df.index.strftime('%Y-%m')
df['s2_ndvi_month'] = ym.map(nm['s2_ndvi_mean'])
df['viirs_nightlight_month'] = ym.map(nm['viirs_nightlight_radiance'])

# --- Calendar ---
hol = holidays.country_holidays('IN', subdiv='GJ', years=range(2017, 2027))
df['dow'] = df.index.dayofweek; df['month'] = df.index.month; df['year'] = df.index.year
df['is_weekend'] = (df.dow >= 5).astype(int)
df['is_holiday'] = [int(x in hol) for x in df.index.date]
df['holiday_name'] = [hol.get(x, '') for x in df.index.date]
diwali = [x for x, nme in hol.items() if 'diwali' in nme.lower() or 'deepavali' in nme.lower()]
df['days_from_diwali'] = [min((abs((pd.Timestamp(x) - dd).days) for x in diwali), default=np.nan) for dd in df.index]
uttarayan = pd.to_datetime([f'{y}-01-14' for y in range(2017, 2027)])
df['is_uttarayan'] = df.index.normalize().isin(uttarayan.union(uttarayan + pd.Timedelta(days=1))).astype(int)
df['covid_lockdown'] = ((df.index >= '2020-03-25') & (df.index <= '2020-05-31')).astype(int)
season = {12: 'winter', 1: 'winter', 2: 'winter', 3: 'summer', 4: 'summer', 5: 'summer',
          6: 'monsoon', 7: 'monsoon', 8: 'monsoon', 9: 'monsoon', 10: 'post_monsoon', 11: 'post_monsoon'}
df['season'] = df.month.map(season)

df.to_csv(f'{O}/vadodara_daily_2017_2026.csv')
cov = pd.DataFrame({'first_date': df.apply(lambda s: s.first_valid_index()), 'last_date': df.apply(lambda s: s.last_valid_index()),
                    'days_with_data': df.notna().sum(), 'share_of_days': (df.notna().mean()).round(3)})
cov.to_csv(f'{O}/coverage_by_column.csv')
print(df.shape); print(cov.to_string())
