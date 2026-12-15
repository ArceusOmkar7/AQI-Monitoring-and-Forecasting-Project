"""Download active-fire locations from ISRO Bhuvan (NRSC Disaster Services,
"Forest Fire" alerts) and keep detections within 100 km of Bhayli.

NRSC receives and processes the satellite passes at its own ground station
(Shadnagar). Bhuvan's per-date service returns the JPSS-1 (NOAA-20) VIIRS
detections for India at 375 m (I-band) and 750 m (M-band). Only the 375 m
product is used: the 750 m points are the SAME fires detected at coarser
resolution, so counting both would double count.

Archive starts in December 2018 for this service; the per-date JPSS-1 archive
lags real time (on 15 Dec 2026 it ended at 29 Nov 2026), so empty days within
the last 45 days are re-checked on every run. Days on which Bhuvan returns
no detection anywhere in India are treated as "no data" (India always has
active fires somewhere), not as zero fires.

Resumable: already-processed dates are skipped. Polite: at most 4 requests in parallel.

Output: data/raw/fires_isro_bhuvan/bhuvan_fires_bhayli100km.csv   (points)
        data/raw/fires_isro_bhuvan/bhuvan_daily_coverage.csv        (per-date India-wide counts)
"""
import re, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.http import get

URL = "https://bhuvan-app1.nrsc.gov.in/disaster/usrtasks/fire/createkml_forestfirecurr.php"
START = date(2018, 6, 1)
MAX_KM = max(C.FIRE_RADII_KM)
PTS = C.RAW_FIRES / "bhuvan_fires_bhayli100km.csv"
COV = C.RAW_FIRES / "bhuvan_daily_coverage.csv"
PAT = re.compile(r"Acquisition date :</td><td>([^<]+)</td></tr><tr><td>Satellite:</td><td>([^<]+)</td>.*?"
                 r"<coordinates>([-\d.]+),([-\d.]+)</coordinates>", re.S)


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def fetch_day(ds):
    """Download + parse one date. Returns (coverage_row, near_points) or None on failure."""
    try:
        kml = get(URL, {"ctr": 1, "date": ds}, timeout=(10, 45), retries=4).text  # (connect, read) seconds
    except RuntimeError as e:
        print(ds, "failed:", str(e)[:80], flush=True)
        return None
    rows = pd.DataFrame(PAT.findall(kml), columns=["acq_time", "satellite", "lon", "lat"])
    rows[["lon", "lat"]] = rows[["lon", "lat"]].astype(float)
    is375 = rows.satellite.str.contains("375")
    near = rows[is375].copy()
    near["dist_km"] = haversine_km(C.LAT, C.LON, near.lat, near.lon)
    near = near[near.dist_km <= MAX_KM]
    near.insert(0, "date", ds)
    cov = {"date": ds, "india_detections_375m": int(is375.sum()), "india_detections_all": len(rows),
           "within_100km_375m": len(near)}
    return cov, near


def main(end=None, workers=4):
    end = end or date.today() - timedelta(days=1)
    done = set()
    if COV.exists():
        cov0 = pd.read_csv(COV)
        recent = pd.to_datetime(cov0.date) >= pd.Timestamp(end) - pd.Timedelta(days=45)
        # empty recent days may simply not be published yet -> fetch them again
        cov0 = cov0[~(recent & (cov0.india_detections_375m == 0))]
        cov0.to_csv(COV, index=False)
        done = set(cov0.date)
    todo = [(START + timedelta(days=i)).isoformat() for i in range((end - START).days + 1)]
    todo = [d for d in todo if d not in done]
    print(f"{len(todo)} dates to fetch", flush=True)
    n = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(fetch_day, d) for d in todo]
        for fut in as_completed(futures):   # write as results arrive (no head-of-line blocking)
            res = fut.result()
            if res is None:
                continue
            cov, near = res
            if len(near):
                near.to_csv(PTS, mode="a", header=not PTS.exists(), index=False)
            pd.DataFrame([cov]).to_csv(COV, mode="a", header=not COV.exists(), index=False)
            n += 1
            if n % 100 == 0:
                print(cov["date"], "processed", n, flush=True)
    cov = pd.read_csv(COV).drop_duplicates("date").sort_values("date")
    cov.to_csv(COV, index=False)
    if PTS.exists():  # an interrupted run can leave a day's points twice
        pts = pd.read_csv(PTS).drop_duplicates().sort_values(["date", "acq_time"])
        pts.to_csv(PTS, index=False)
    have = cov[cov.india_detections_375m > 0]
    print(f"dates processed: {len(cov)}, with data: {len(have)}, first with data: {have.date.min()}, last: {have.date.max()}")


if __name__ == "__main__":
    main()
