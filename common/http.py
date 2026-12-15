"""Small HTTP helper with retries (used by all download scripts)."""
import time
import requests

HEADERS = {"User-Agent": "aqi-research-pipeline/1.0"}


def get(url, params=None, retries=4, timeout=120, stream=False):
    last = None
    for attempt in range(retries):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=timeout, stream=stream)
            if r.status_code == 200:
                return r
            last = f"HTTP {r.status_code}: {r.text[:200]}"
        except requests.RequestException as e:  # network hiccup
            last = str(e)
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"GET failed for {url}: {last}")
