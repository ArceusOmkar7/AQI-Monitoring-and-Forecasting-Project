"""Snapshot CPCB's real-time AQI feed for Vadodara (Government of India Open
Data platform, data.gov.in; publisher: CPCB / MoEFCC).

The feed has no history: each call returns the CURRENT values. Running this
script once a day (it is part of `06_forecast/forecast_next_15_days.py --refresh`)
builds up a log, which removes the ~4-day delay of the OpenAQ archive.

Each record is one pollutant at one station with min / max / avg over the
last 24 hours. The values are CPCB AQI SUB-INDICES, not concentrations
(e.g. CO "96" is a sub-index; 96 mg/m3 CO would be physically impossible).

API key: set the environment variable DATA_GOV_IN_API_KEY (free registration
on data.gov.in). Without it, the public demo key from the data.gov.in
documentation is used, which is rate-limited and meant for testing only.
If the feed cannot be reached (no key, throttled, offline) the script exits
normally and the forecast automatically falls back to the 4-day archive model.

Output: data/raw/ground_cpcb_live/vadodara_snapshots.csv (appended, one row per pollutant per snapshot)
"""
import os, sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C
from common.http import get

URL = "https://api.data.gov.in/resource/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69"
DEMO_KEY = "579b464db66ec23bdd000001cdd3946e44ce4aad7209ff7b23ac571b"
OUT = C.RAW_GROUND_LIVE / "vadodara_snapshots.csv"


def main():
    key = os.environ.get("DATA_GOV_IN_API_KEY")
    if not key:
        print("DATA_GOV_IN_API_KEY not set -> using the public demo key (testing only)")
        key = DEMO_KEY
    try:
        js = get(URL, {"api-key": key, "format": "json", "limit": 100, "filters[city]": "Vadodara"}).json()
    except Exception as e:  # never block the pipeline: the forecast falls back to the archive model
        print(f"CPCB live feed unavailable ({str(e)[:100]}); forecast will use the OpenAQ archive (latency 4 d)")
        return
    recs = pd.DataFrame(js.get("records", []))
    if recs.empty:
        print("no records returned; forecast will use the OpenAQ archive (latency 4 d)"); return
    recs["fetched_at"] = datetime.now().isoformat(timespec="seconds")
    recs = recs.rename(columns={"min_value": "subindex_min", "max_value": "subindex_max", "avg_value": "subindex_avg"})
    cols = ["fetched_at", "station", "last_update", "latitude", "longitude", "pollutant_id", "subindex_min", "subindex_max", "subindex_avg"]
    recs = recs[cols]
    if OUT.exists():
        old = pd.read_csv(OUT, dtype=str)
        key_cols = ["station", "last_update", "pollutant_id"]
        recs = recs[~recs.set_index(key_cols).index.isin(old.set_index(key_cols).index)]
    if len(recs):
        recs.to_csv(OUT, mode="a", header=not OUT.exists(), index=False)
    print(f"{len(recs)} new records; stations: {sorted(set(js['records'][i]['station'] for i in range(len(js['records']))))}")
    print(pd.read_csv(OUT).tail(8).to_string(index=False))


if __name__ == "__main__":
    main()
