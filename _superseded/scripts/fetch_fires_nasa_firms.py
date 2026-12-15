"""Download NASA FIRMS active-fire detections (MODIS + VIIRS S-NPP) for India
and keep only detections within 100 km of Bhayli.

Active fires are the satellite proxy for open biomass / crop-residue / waste
burning. The public yearly country archives exist for completed years only
(2022-2025); the current year needs a free FIRMS MAP_KEY (see README).

Output: data/raw/fires_nasa_firms/firms_<sensor>_<year>_bhayli100km.csv
"""
import io, sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.http import get

BASE = "https://firms.modaps.eosdis.nasa.gov/data/country/{s}/{y}/{s}_{y}_India.csv"
SENSORS = ["modis", "viirs-snpp"]
MAX_KM = max(C.FIRE_RADII_KM)


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def main():
    for s in SENSORS:
        for y in range(2022, 2027):
            out = C.RAW_FIRES / f"firms_{s}_{y}_bhayli{MAX_KM}km.csv"
            if out.exists():
                print("exists", out.name); continue
            try:
                r = get(BASE.format(s=s, y=y), timeout=600, retries=2)
            except RuntimeError as e:
                print(f"{s} {y}: not available ({str(e)[:60]})"); continue
            df = pd.read_csv(io.BytesIO(r.content))
            df["dist_km"] = haversine_km(C.LAT, C.LON, df.latitude, df.longitude)
            near = df[df.dist_km <= MAX_KM].copy()
            near.to_csv(out, index=False)
            print(f"{s} {y}: {len(df):7d} India detections, {len(near):5d} within {MAX_KM} km")


if __name__ == "__main__":
    main()
