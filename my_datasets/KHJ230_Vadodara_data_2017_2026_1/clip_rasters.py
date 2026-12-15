import rasterio, numpy as np, json, sys
from rasterio.windows import from_bounds
src_dir, out_dir = sys.argv[1], sys.argv[2]
B=(73.05,22.15,73.32,22.45)  # Vadodara city study box (W,S,E,N)
stats={}
def clip(name,out):
    with rasterio.open(f'{src_dir}/{name}') as s:
        w=from_bounds(*B,transform=s.transform); a=s.read(1,window=w)
        prof=s.profile; prof.update(height=a.shape[0],width=a.shape[1],transform=s.window_transform(w),compress='deflate')
        with rasterio.open(f'{out_dir}/{out}','w',**prof) as d: d.write(a,1)
        return a, s.nodata
for y in [2017,2018,2019,2020]:
    a,nd=clip(f'wp_{y}.tif',f'vadodara_population_worldpop_{y}_1km.tif'); a=a[a!=nd] if nd is not None else a
    stats[f'population_{y}']=float(a[a>0].sum())
names={10:'tree',20:'shrub',30:'grass',40:'crop',50:'built',60:'bare',80:'water',90:'wetland'}
for y in [2020,2021]:
    a,_=clip(f'wc{y}.tif',f'vadodara_landcover_worldcover_{y}_10m.tif')
    tot=a.size; stats[f'landcover_{y}']={names.get(int(k),str(k)):round(float((a==k).sum())/tot,4) for k in np.unique(a)}
a,_=clip('dem.tif','vadodara_elevation_copdem_30m.tif')
stats['elevation_m']={'min':float(a.min()),'max':float(a.max()),'mean':round(float(a.mean()),1)}
json.dump(stats,open(f'{out_dir}/static_layers_summary.json','w'),indent=1); print(json.dumps(stats,indent=1))
