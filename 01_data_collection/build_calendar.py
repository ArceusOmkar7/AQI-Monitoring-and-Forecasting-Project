"""Build a calendar of festivals/events that change emissions in Vadodara.

Dates are from the Government of India / Gujarat public-holiday lists
(Diwali, Holi) and the Hindu lunar calendar (Navratri). Diwali fireworks are
the largest short-term emission event; Navratri (very large in Vadodara)
raises night-time traffic; Uttarayan (14 Jan) is a fixed solar date.

Output: data/raw/calendar/festivals.csv
"""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config as C

DIWALI = ["2022-10-24", "2023-11-12", "2024-10-31", "2025-10-20", "2026-11-08", "2027-10-29"]
HOLI = ["2023-03-08", "2024-03-25", "2025-03-14", "2026-03-04", "2027-03-22"]
NAVRATRI = [("2022-09-26", "2022-10-04"), ("2023-10-15", "2023-10-23"),
            ("2024-10-03", "2024-10-11"), ("2025-09-22", "2025-10-01"),
            ("2026-10-11", "2026-10-19")]
UTTARAYAN = [f"{y}-01-14" for y in range(2023, 2028)]

rows = []
for d in DIWALI:
    rows.append((d, "diwali"))
for d in HOLI:
    rows.append((d, "holi"))
for d in UTTARAYAN:
    rows.append((d, "uttarayan"))
for a, b in NAVRATRI:
    for d in pd.date_range(a, b):
        rows.append((d.date().isoformat(), "navratri"))

df = pd.DataFrame(rows, columns=["date", "event"]).sort_values("date")
df.to_csv(C.RAW_CALENDAR / "festivals.csv", index=False)
print(df.event.value_counts())
