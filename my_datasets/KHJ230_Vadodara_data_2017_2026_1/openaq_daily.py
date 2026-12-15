"""OpenAQ archive files -> hourly and daily pollutant tables, plus CPCB AQI (daily)."""
import glob, sys
import numpy as np
import pandas as pd

src, name, out = sys.argv[1], sys.argv[2], sys.argv[3]
df = pd.concat([pd.read_csv(f) for f in glob.glob(f'{src}/*.csv.gz')], ignore_index=True)
df['datetime'] = pd.to_datetime(df['datetime'].str[:19])          # local time (IST)
df['key'] = df['parameter'] + '_' + df['units'].str.replace('µg/m³', 'ugm3').str.replace('mg/m³', 'mgm3').str.replace('[^A-Za-z0-9]', '', regex=True)
df = df[df['value'] > -1]
hourly = df.pivot_table(index=df['datetime'].dt.floor('h'), columns='key', values='value', aggfunc='mean').sort_index()
hourly.index.name = 'hour'
hourly.to_csv(f'{out}/{name}_hourly.csv')

# CPCB breakpoints: (conc_lo, conc_hi, aqi_lo, aqi_hi)
BP = {
    'pm10': [(0, 50, 0, 50), (51, 100, 51, 100), (101, 250, 101, 200), (251, 350, 201, 300), (351, 430, 301, 400), (431, 1e9, 401, 500)],
    'pm25': [(0, 30, 0, 50), (31, 60, 51, 100), (61, 90, 101, 200), (91, 120, 201, 300), (121, 250, 301, 400), (251, 1e9, 401, 500)],
    'no2': [(0, 40, 0, 50), (41, 80, 51, 100), (81, 180, 101, 200), (181, 280, 201, 300), (281, 400, 301, 400), (401, 1e9, 401, 500)],
    'so2': [(0, 40, 0, 50), (41, 80, 51, 100), (81, 380, 101, 200), (381, 800, 201, 300), (801, 1600, 301, 400), (1601, 1e9, 401, 500)],
    'co': [(0, 1.0, 0, 50), (1.1, 2.0, 51, 100), (2.1, 10, 101, 200), (10.1, 17, 201, 300), (17.1, 34, 301, 400), (34.1, 1e9, 401, 500)],  # mg/m3
    'o3': [(0, 50, 0, 50), (51, 100, 51, 100), (101, 168, 101, 200), (169, 208, 201, 300), (209, 748, 301, 400), (749, 1e9, 401, 500)],
}
def sub(x, p):
    if pd.isna(x): return np.nan
    for lo, hi, a, b in BP[p]:
        if x <= hi: return a + (b - a) * (max(x, lo) - lo) / (hi - lo) if hi < 1e9 else 500
    return 500

def col(prefix):
    # OpenAQ labels CPCB gas values 'ppb' for most of 2026, but the numbers match CPCB's native
    # units (ug/m3 for NO2/SO2/NO, mg/m3 for CO). Treat them as native and splice with the ug/m3 series.
    out = pd.Series(np.nan, index=hourly.index)
    for k in [k for k in hourly.columns if k.startswith(prefix + '_')]:
        v = hourly[k]
        if prefix == 'co' and 'ugm3' in k: v = v / 1000.0       # -> mg/m3
        out = out.combine_first(v)
    return out

d = pd.DataFrame(index=pd.date_range(hourly.index.min().normalize(), hourly.index.max().normalize(), freq='D'))
cnt = hourly.notna().resample('D').sum()
for p, key in [('pm10', 'pm10'), ('pm25', 'pm25'), ('no2', 'no2'), ('so2', 'so2'), ('nh3', 'nh3'), ('no', 'no'), ('nox', 'nox')]:
    s = col(key)
    if s.notna().any():
        m = s.resample('D').mean(); n = s.resample('D').count()
        d[f'{p}_24h'] = m.where(n >= 16)
co = col('co')
if co.notna().any():
    d['co_8hmax_mgm3'] = co.rolling('8h', min_periods=6).mean().resample('D').max()
o3 = col('o3')
if o3.notna().any():
    d['o3_8hmax'] = o3.rolling('8h', min_periods=6).mean().resample('D').max()
for c in ['temperature_c', 'relativehumidity_', 'wind_speed_ms', 'wind_direction_deg']:
    m = [k for k in hourly.columns if k.startswith(c.split('_')[0])]
    if m: d[m[0] + '_mean'] = hourly[m[0]].resample('D').mean()

si = pd.DataFrame({p: d[c].map(lambda x, p=p: sub(x, p)) for p, c in
                   [('pm10', 'pm10_24h'), ('pm25', 'pm25_24h'), ('no2', 'no2_24h'), ('so2', 'so2_24h'),
                    ('co', 'co_8hmax_mgm3'), ('o3', 'o3_8hmax')] if c in d})
n_ok = si.notna().sum(axis=1); has_pm = si[['pm10', 'pm25']].notna().any(axis=1) if {'pm10', 'pm25'} <= set(si) else False
d['aqi_computed'] = si.max(axis=1).where((n_ok >= 3) & has_pm).round()
d['aqi_prominent'] = si.fillna(-1).idxmax(axis=1).where(d['aqi_computed'].notna())
for p in si: d[f'subindex_{p}'] = si[p].round()
d.index.name = 'date'
d.to_csv(f'{out}/{name}_daily.csv')
print(name, hourly.shape, d.shape, d.index.min().date(), d.index.max().date())
print(d.notna().mean().round(2).to_string())
