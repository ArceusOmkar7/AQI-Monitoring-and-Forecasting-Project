# Phase 8: Ground-calibrated 15-day forecast (two-stage model)

**Goal:** turn the CAMS-scale forecast from phase 5 into a forecast of the **AQI that CPCB actually reports for Vadodara**, and measure its accuracy honestly.

- **Script:** `train_calibration.py`, run twice:
  - `--latency 4`: ground data from the OpenAQ archive, about 4 days old. Always available.
  - `--latency 0`: ground data from the **CPCB real-time feed on data.gov.in**, the Government of India open-data platform. The value for the origin day is available.
- **Outputs**, one set per latency (`latency_4d`, `latency_0d`):
  - `results/latency_<L>d/` (metrics, CV predictions, model selection)
  - `figures/latency_<L>d/`
  - `models/mos_{aqi,pm2_5}_latency_<L>d.joblib`
  - `data/processed/mos_training_rows_*_latency_<L>d.csv`
- **Run logs:** `run_log_latency_4d.txt`, `run_log_latency_0d.txt`

## 1. Why two stages?
- **Stage 1 (phase 5):** LightGBM trained on 4 years of CAMS data. It knows the *weather-driven ups and downs* very well, but on the CAMS scale, which is biased (see phase 7).
- **Ground data:** this has the *true level*, but covers only ~10 months (2026). That is far too little to train a 15-day forecaster from scratch.
- **Stage 2 (this phase):** **Model Output Statistics (MOS)**. This is the standard method weather and air-quality services use to correct a model's systematic errors with observations. A small regression maps the stage-1 forecast, plus the latest ground observations, to the ground AQI.

```
weather forecast ─┐
CAMS history ─────┼─► Stage 1: LightGBM (h = 1..15) ─► CAMS-scale AQI / PM2.5 ─┐
                  │                                                           ├─► Stage 2: MOS ─► ground-scale AQI / PM2.5
CPCB ground data (live feed: day t; archive: t − 4) ──────────────────────────┘
```

## 2. Design choices
| Choice | Reason |
|---|---|
| **Ground features use only data that exists at issue time** | **Archive model:** the OpenAQ archive lags real time by about 3–4 days, so it uses t − 4. **Live model:** the CPCB real-time feed is current, so it uses day t. Each model is trained with exactly the delay it will face in use. |
| **Stage-1 inputs are genuine out-of-sample forecasts for 2026** | The stage-1 models were trained only on data up to 2025-12-31 |
| **Rows from all 15 horizons are pooled**, with h as a feature where relevant | This gives about 4,300 rows instead of about 290 per horizon |
| **Two cross-validation schemes** | **LOMO** (leave one month out) tests interpolation. **FWD** (forward-chaining: train on earlier months only, predict May–Dec) is the strict "real use" test. |
| **Realistic re-test** | Stage-1 forecasts and weather were rebuilt from **real archived weather forecasts** (leads 1–7 days) |

## 3. Candidates and selection (archive model, latency 4 days)
**Selection rule:** the lowest **average MAE across LOMO and FWD**, so the model must work in both settings.

### Ground AQI (MAE in AQI points; all horizons pooled)
| Model | LOMO MAE | FWD MAE | **Average** | LOMO category accuracy |
|---|---|---|---|---|
| Raw stage-1 forecast (uncalibrated) | 40.6 | 30.9 | 35.7 | 63.1 % |
| Ground persistence (value at t − 4) | 24.9 | 18.5 | 21.7 | 62.1 % |
| Linear bias correction (a + b × stage-1) | 20.0 | 17.9 | 19.0 | 71.6 % |
| Ridge-MOS, 18 features (stage-1 + ground + weather) | 19.3 | 26.6 | 23.0 | 72.7 % |
| LightGBM-MOS, 18 features | 20.0 | 23.0 | 21.5 | 72.2 % |
| **Compact Ridge (stage-1 + recent ground), selected** | **18.0** | **15.7** | **16.9** | **73.5 %** |

### Ground PM2.5 (MAE in µg/m³)
| Model | LOMO | FWD | **Average** |
|---|---|---|---|
| Raw stage-1 forecast | 16.5 | 13.4 | 15.0 |
| Linear bias correction | 11.3 | 10.8 | 11.0 |
| Ridge-MOS, 18 features | 10.5 | 14.1 | 12.3 |
| **Compact Ridge (selected)** | **10.9** | **9.9** | **10.4** |

**Why the compact model wins:** with only 10 months of ground data, the 18-feature models fit the LOMO folds well but **fail the strict forward test**. When trained on Feb–Apr only, they have never seen a monsoon. The 3-feature model (stage-1 forecast, ground value at t − 4, 7-day ground mean) is robust in both tests.

The compact model was added as a candidate after the first comparison. That is one extra candidate judged on the same CV, so treat its small margin over linear correction (16.9 vs 19.0) with appropriate caution.

**Selected model (standardised Ridge coefficients for AQI):**
```
ground AQI ≈ 105.8 + 13.2·z(stage-1 AQI) + 5.1·z(ground 7-day mean at t−4) − 1.3·z(ground AQI at t−4)
```
The stage-1 forecast carries most of the information. The recent ground level anchors the absolute scale.

**Fallback:** if fewer than 3 valid ground days exist in the window from t − 10 to t − 4, the forecast automatically uses the linear bias correction, which needs only stage-1. Its MAE is about 19 AQI points.

## 4. Accuracy of the calibrated forecast (archive model; see section 5 for the live-feed model)
### By horizon (ground AQI)
| h (days) | 1 | 3 | 7 | 15 |
|---|---|---|---|---|
| LOMO MAE | 17.6 | 18.0 | 18.1 | 18.4 |
| FWD MAE | 15.5 | 15.9 | 15.6 | 15.8 |
| **MAE with REAL weather forecasts** | **17.9** | **18.7** | **18.2** | – |
| Category accuracy (LOMO) | 74 % | 74 % | 74 % | 73 % |
| Uncalibrated stage-1 MAE (real forecasts) | 41.0 | 43.3 | 42.3 | – |

### Ground PM2.5
| h (days) | 1 | 3 | 7 | 15 |
|---|---|---|---|---|
| LOMO MAE / R² | 9.8 / 0.55 | 11.0 / 0.46 | 10.9 / 0.45 | 11.2 / 0.43 |
| FWD MAE / R² | 9.4 / 0.57 | 10.1 / 0.52 | 9.9 / 0.53 | 10.2 / 0.48 |
| With real weather forecasts | 9.8 / 0.53 | 10.9 / 0.46 | 11.2 / 0.40 | – |

### What these numbers mean
- **Calibration halves the error.** Ground-AQI MAE drops from about 41 to about 18, and the +28 AQI bias is removed. The AQI category is right on **about 74 %** of days, up from 63 %.
- **Accuracy stays flat across horizons and holds up with real weather forecasts.** For the ground series, most of the predictable signal is the *level and season*, which stays predictable 15 days out.
- **The ground AQI has low R² (about 0.2) and PM2.5 has R² of about 0.5.** The ground AQI is very flat, sitting at 80–110 most of the year because CO keeps it near 100, with sudden short spikes. Those spikes (Feb, mid-Oct, mid-Nov 2026) are **not** predicted, so they dominate the remaining error. PM2.5 varies more smoothly and is forecast better.
- **Ten months of ground data, one station.** The calibration should be refit as more ground data arrives. Retraining is automatic: run `python 08_calibrated_forecast/train_calibration.py`. Seasons covered only once (Feb, Nov–Dec) are the least certain.

## 5. Live CPCB feed (latency 0 days) vs archive (latency 4 days)
The CPCB real-time feed on data.gov.in publishes each pollutant's **24-hour average AQI sub-index**, updated hourly. The feed has no history, so `01_data_collection/fetch_ground_live_cpcb.py` logs a snapshot on every run. Each snapshot is assigned to the calendar day of its 24-hour window's midpoint, and the PM2.5 concentration is recovered by inverting the CPCB sub-index (`common/ground.py`).

The live model was trained on the same OpenAQ history (an identical CPCB record) with a 0-day delay, then scored with the same tests.

**Ground AQI, compact Ridge model (MAE in AQI points)**

| | Archive (latency 4 d) | **Live feed (latency 0 d)** |
|---|---|---|
| Selection score (mean of LOMO and FWD) | 16.88 | **16.64** |
| h = 1, real weather forecasts | 17.87 | **17.08** |
| h = 3, real weather forecasts | 18.70 | **17.92** |
| h = 7, real weather forecasts | 18.17 | 18.34 |
| h = 15, FWD | 15.78 | **15.40** |

**Ground PM2.5 (MAE in µg/m³)**

| | Archive | **Live** |
|---|---|---|
| Selection score | 10.42 | **10.32** |
| h = 1 / 3 / 7, real weather forecasts | 9.83 / 10.88 / 11.20 | **9.52 / 10.67 / 11.00** |

**What this shows**
- **The live feed improves days 1–5** by about 0.4–0.8 AQI points.
- **From day 7 on, the two are equal** within noise (±0.3).
- **Deployment rule:** the forecast uses the live model when a CPCB live value exists for the origin day, or the day after it, which is already observed when the forecast is issued. Otherwise it falls back to the archive model. The `calibration` column of the forecast shows which was used.

**Caveat:** a snapshot covers the 24 hours before its update time, which is not exactly a calendar day. The difference is at most about 12 hours of averaging window, and it will be measured once the logged snapshots overlap the OpenAQ archive.

## 6. Ablation: boundary-layer height (ERA5 BLH from the team pack)
| | LOMO MAE | FWD MAE |
|---|---|---|
| Ridge-MOS (18 features) | 19.3 | 26.6 |
| + BLH | 18.8 | 28.5 |

BLH correlates with ground AQI (Spearman −0.42), but it adds no robust skill on top of the stage-1 forecast, which already encodes the weather. It is **not used**.

## 7. Files
All paths below are inside `results/latency_<L>d/` or `figures/latency_<L>d/`.

| File | Content |
|---|---|
| `results/{aqi,pm2_5}_{LOMO,FWD}_summary.csv` | All candidates, all metrics |
| `results/{aqi,pm2_5}_{LOMO,FWD}_by_horizon.csv` | Per-horizon metrics |
| `results/{aqi,pm2_5}_selection.csv` | The selection-rule table |
| `results/{aqi,pm2_5}_realistic_nwp_eval.csv` | Scores with real weather forecasts |
| `results/{aqi,pm2_5}_ridge_standardised_coefficients.csv` | Model coefficients |
| `figures/{aqi,pm2_5}_calibrated_vs_actual.png` | Calibrated vs uncalibrated vs ground, h = 1/7/15 |
| `figures/{aqi,pm2_5}_mae_vs_horizon.png` | Error by horizon for all candidates |
| `figures/aqi_category_confusion_raw_vs_calibrated.png` | Category confusion matrices before and after calibration |
