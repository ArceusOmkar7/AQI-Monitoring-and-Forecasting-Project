"""Download CPCB ground measurements for Vadodara's continuous station
(Bapunagar CAAQMS, operated for CPCB/GPCB) from the OpenAQ public archive on
AWS S3 (no API key needed). Data is at 15-minute resolution and is updated with a
~3-4 day delay.

Incremental: only daily files not yet on disk are downloaded.

Output: data/raw/ground_cpcb_openaq/bapunagar/<YYYYMMDD>.csv.gz   (as published)
        data/raw/ground_cpcb_openaq/bapunagar_hourly.csv          (hourly means, wide)
"""
import io, re, sys, gzip
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.http import get

BUCKET = "https://openaq-data-archive.s3.amazonaws.com"
LOC = C.BAPUNAGAR_OPENAQ_ID
OUT = C.RAW_GROUND / "bapunagar"; OUT.mkdir(parents=True, exist_ok=True)


def list_keys(prefix):
    keys, token = [], None
    while True:
        params = {"list-type": "2", "prefix": prefix}
        if token:
            params["continuation-token"] = token
        xml = get(BUCKET + "/", params).text
        keys += re.findall(r"<Key>([^<]+)</Key>", xml)
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", xml)
        if not m:
            return keys
        token = m.group(1)


def main():
    keys = list_keys(f"records/csv.gz/locationid={LOC}/")
    new = 0
    for k in keys:
        day = re.search(r"-(\d{8})\.csv\.gz$", k).group(1)
        f = OUT / f"{day}.csv.gz"
        # always refresh the last 3 files on disk (late-arriving records)
        if f.exists() and day < sorted(p.name[:8] for p in OUT.glob("*.csv.gz"))[-3:][0]:
            continue
        f.write_bytes(get(f"{BUCKET}/{k}").content); new += 1
    print(f"{len(keys)} daily files listed, {new} downloaded/refreshed")

    df = pd.concat([pd.read_csv(p) for p in sorted(OUT.glob("*.csv.gz"))], ignore_index=True)
    df["time"] = pd.to_datetime(df["datetime"].str[:19])  # local time, IST
    df["key"] = df["parameter"] + "|" + df["units"]
    df = df[df["value"] > -1]
    hourly = df.pivot_table(index=df["time"].dt.floor("h"), columns="key", values="value", aggfunc="mean").sort_index()
    hourly.index.name = "hour"
    hourly.to_csv(C.RAW_GROUND / "bapunagar_hourly.csv")
    meta = df.iloc[0]
    print(f"station: {meta['location']}  lat {meta['lat']} lon {meta['lon']}")
    print(f"hourly rows: {len(hourly)}  {hourly.index.min()} -> {hourly.index.max()}")
    print("columns (parameter|units):", list(hourly.columns))


if __name__ == "__main__":
    main()
