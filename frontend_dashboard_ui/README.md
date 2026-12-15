# Bhayli Air: KHJ230 dashboard

A web dashboard for the KHJ230 AQI system. It shows:
- the **CPCB-calibrated 15-day AQI forecast** for Bhayli, Vadodara;
- **live station readings**;
- the **pollution drivers and hotspots** (evidence for the remedy module);
- the **data sources and EDA** behind the model.

It reads the backend pipeline's output files **read-only**. Nothing outside this folder is ever modified.

## Run it
```bash
# from the project root (needs: fastapi, uvicorn, pandas, requests, all already installed)
python frontend_dashboard_ui/run_dashboard.py              # opens http://127.0.0.1:8230
python frontend_dashboard_ui/run_dashboard.py --port 9000 --no-browser
```
Run the backend first so the outputs exist. To refresh the forecast before a demo, run this, then reload the page:
```bash
python 06_forecast/forecast_next_15_days.py --refresh
```
The dashboard itself never starts the pipeline, by design for the exhibition.

**Offline:** everything works from local files, and fonts are bundled. Only the "Fetch latest reading" button on Live stations needs the internet. If the internet is down, the button shows the last reading the backend logged, clearly labelled.

## Pages
| Page | What it shows | Backend files it reads |
|---|---|---|
| **15-day forecast** | Selected day as a grid-built AQI numeral with its CPCB category and 80 % range; 15 day cells on one fixed 0–300 scale (days 1–7 validated, days 8–15 seasonal guidance, hatched); observed vs forecast timeline (time-proportional); day-by-day table; error by day ahead; how the two-stage model works. Use ← → to step days. | `06_forecast/outputs/latest_forecast.csv`, `data/processed/ground_bapunagar_daily.csv`, `data/raw/ground_cpcb_live/vadodara_snapshots.csv`, `08_calibrated_forecast/results/latency_*d/aqi_realistic_nwp_eval.csv` |
| **Live stations** | CPCB Bapunagar now: AQI, pollutant sub-indices, freshness and status (Live / Last logged / Unavailable). Last 30 archived days, a station map, and the source registry, including the slot for the team API. | live call to data.gov.in (in memory only), the files above |
| **Drivers & hotspots** | A sources → evidence → remedies table; construction (GujRERA); daily pollution cycle; dust signature; traffic (Vahan); land use; fires (ISRO Bhuvan); roads and industry; VMC tenders | `09_drivers_and_hotspots/tables/*` |
| **Data & EDA** | Dataset catalogue (provider, role, coverage, legitimacy, why chosen, limits); every tested or rejected alternative; stage-1 accuracy; ground-data validation; 22 EDA and validation charts with explanations (click to enlarge) | `03_eda/tables/*`, `03_eda/figures/*`, `07_ground_truth_validation/*`, `05_modeling/results/test_summary.csv`, dataset `metadata.json` files |

## Adding the team's real-time API
Edit `config/sources.json`, entry `team_api`:
1. Set `url` to the API endpoint. It must return JSON: a list, `{"records": [...]}` or `{"data": [...]}`.
2. Map your field names in `field_map` (station, timestamp, aqi, pm2_5, pm10).
3. If a key is needed, set the environment variable named in `api_key_env` (default `KHJ230_TEAM_API_KEY`). It is sent as `Authorization: Bearer <key>`.
4. Set `"enabled": true` and restart the dashboard.

For the CPCB feed, set your own data.gov.in key as `DATA_GOV_IN_API_KEY`. Otherwise the public, rate-limited demo key is used.

## Structure
```
frontend_dashboard_ui/
├── run_dashboard.py        starts the server (uvicorn) and opens the browser
├── server/app.py           FastAPI: read-only JSON API + serves web/
├── server/catalog.py       dataset catalogue, rejected sources, chart explanations (from the project docs)
├── config/sources.json     real-time source registry (CPCB data.gov.in, CPCB archive, team API slot)
├── web/                    index.html · styles.css · app.js · fonts/ (self-hosted Chakra Petch + Archivo)
├── tools/capture.py        dev-only screenshot helper (Chrome DevTools)
├── PRODUCT.md, DESIGN.md   product and design-system records
└── .impeccable/            design decision records and review captures
```

### API (all GET, read-only)
| Endpoint | Returns |
|---|---|
| `/api/overview` | Site, station and backend file timestamps |
| `/api/forecast` | 15 forecast days, last 45 ground days, skill by horizon |
| `/api/live?refresh=1` | Every configured source and its status (live calls cached 10 min) |
| `/api/drivers` | Hotspot evidence and driver tables |
| `/api/data` | Catalogue, rejected sources, figures, key findings, validation |
| `/figures/{eda,validation,drivers}/<file>.png` | Backend charts (path-guarded) |
| `/api/docs` | Interactive API docs |

## Safety and honesty rules built in
- **No backend writes:** the dashboard never writes to backend files and never runs the pipeline.
- **Errors without secrets:** live-API errors are shown in plain language, with no URLs or keys.
- **Missing data stays missing:** stale or missing data is labelled, never faked; the latest CPCB reading shows its source (live feed or archive) and date.
- **Category colours:** CPCB category colours are always paired with the category name.
