/* KHJ230 Bhayli Air dashboard: reads the backend through /api (read-only). */
"use strict";

const $ = (s, r = document) => r.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (v, d = 0) => (v === null || v === undefined || Number.isNaN(v) ? "–" : Number(v).toFixed(d));
const cache = {};

async function api(path) {
  const r = await fetch(path, { cache: "no-store" });
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(body.error || `Request failed (${r.status})`);
  return body;
}

/* ---------------------------------------------------------- CPCB categories */
const CATS = {
  "Good": { fill: "var(--c-good)", ink: "#fff" },
  "Satisfactory": { fill: "var(--c-sat)", ink: "var(--g7)" },
  "Moderate": { fill: "var(--c-mod)", ink: "var(--g7)" },
  "Poor": { fill: "var(--c-poor)", ink: "var(--g7)" },
  "Very Poor": { fill: "var(--c-vpoor)", ink: "#fff" },
  "Severe": { fill: "var(--c-severe)", ink: "#fff" },
};
const catOf = (aqi) => aqi == null ? null : aqi <= 50 ? "Good" : aqi <= 100 ? "Satisfactory" : aqi <= 200 ? "Moderate" : aqi <= 300 ? "Poor" : aqi <= 400 ? "Very Poor" : "Severe";
const chip = (cat) => cat ? `<span class="chip" style="--fill:${CATS[cat].fill};--ink:${CATS[cat].ink}">${esc(cat)}</span>` : `<span class="chip">No data</span>`;
const POL_NAMES = { pm2_5: "PM2.5", pm10: "PM10", co: "CO", no2: "NO₂", so2: "SO₂", o3: "O₃", OZONE: "O₃", "PM2.5": "PM2.5", PM10: "PM10", CO: "CO", NO2: "NO₂", SO2: "SO₂", NH3: "NH₃" };
const SLASH = `<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M2 16 16 2"/></svg>`;
const ARROW_L = `<svg width="18" height="14" viewBox="0 0 18 14" aria-hidden="true"><path d="M17 7H2M8 1 2 7l6 6"/></svg>`;
const ARROW_R = `<svg width="18" height="14" viewBox="0 0 18 14" aria-hidden="true"><path d="M1 7h15M10 1l6 6-6 6"/></svg>`;
const todayISO = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
/* "15-12-2026 08:00:00" (CPCB feed) or ISO -> "15 Dec 2026, 08:00" */
function stamp(v) {
  if (!v) return "–";
  const m = String(v).match(/^(\d{2})-(\d{2})-(\d{4})[ T](\d{2}):(\d{2})/);
  const d = m ? new Date(+m[3], +m[2] - 1, +m[1], +m[4], +m[5]) : new Date(String(v).replace(" ", "T"));
  if (Number.isNaN(d.getTime())) return String(v);
  return `${d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })}, ${d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}`;
}
const stampShort = (v) => stamp(v).replace(/ \d{4},/, ",");
const isoToText = (t) => String(t || "").replace(/(\d{4})-(\d{2})-(\d{2})/g, (m) => dayLong(m));
const latestLine = (L) => !L ? "–" : L.source === "live" ? `logged ${stamp(L.logged_at)} (24-h window)` : `station archive, ${dayLong(L.date)}`;

/* ---------------------------------------------------------- grid-built numeral */
/* 5x7 cell glyphs: "#" full cell, "." empty, r/n/L/J = 45-degree chamfer cells
   (r cuts the top-left corner, n top-right, L bottom-left, J bottom-right). */
const GLYPHS = {
  "0": ["r###n", "#...#", "#...#", "#...#", "#...#", "#...#", "L###J"],
  "1": [".r#..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
  "2": ["r###n", "....#", "....#", "r###J", "#....", "#....", "#####"],
  "3": ["####n", "....#", "....#", ".####", "....#", "....#", "####J"],
  "4": ["#...#", "#...#", "#...#", "L####", "....#", "....#", "....#"],
  "5": ["#####", "#....", "#....", "####n", "....#", "....#", "####J"],
  "6": ["r###n", "#....", "#....", "####n", "#...#", "#...#", "L###J"],
  "7": ["#####", "...rJ", "..rJ.", ".rJ..", ".#...", ".#...", ".#..."],
  "8": ["r###n", "#...#", "#...#", "#####", "#...#", "#...#", "L###J"],
  "9": ["r###n", "#...#", "#...#", "L####", "....#", "....#", "####J"],
  "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
};
function buildNumeral(el, value, label) {
  const text = value == null ? "--" : String(Math.round(value));
  el.setAttribute("role", "img");
  el.setAttribute("aria-label", label || `AQI ${text}`);
  // keep existing digit elements so cells can animate between values
  while (el.children.length > text.length) el.lastElementChild.remove();
  while (el.children.length < text.length) {
    const d = document.createElement("div");
    d.className = "digit";
    for (let i = 0; i < 35; i++) d.appendChild(document.createElement("i"));
    el.appendChild(d);
  }
  [...text].forEach((ch, k) => {
    const rows = GLYPHS[ch] || GLYPHS["-"];
    const cells = el.children[k].children;
    for (let r = 0; r < 7; r++) for (let c = 0; c < 5; c++) {
      const cell = cells[r * 5 + c];
      cell.style.setProperty("--d", `${(r * 5 + c) * 9 + k * 40}ms`);
      const ch = rows[r][c];
      cell.classList.toggle("on", ch !== ".");
      if ("rnLJ".includes(ch)) cell.dataset.s = ch; else delete cell.dataset.s;
    }
  });
}

/* ---------------------------------------------------------- tiny SVG chart kit */
const svgEl = (w, h, inner, label) => `<div class="scroll-x"><svg class="chart" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(label)}">${inner}</svg></div>`;
function axisY(x0, x1, y, max, ticks, fmtT = (t) => t) {
  return ticks.map((t) => { const yy = y(t); return `<g class="grid"><line x1="${x0}" x2="${x1}" y1="${yy}" y2="${yy}"/></g><text x="${x0 - 8}" y="${yy + 4}" text-anchor="end">${fmtT(t)}</text>`; }).join("");
}
function lineChart({ w = 640, h = 260, labels, series, yMax, yTicks, label, unit = "", xEvery = 1, refLines = [] }) {
  const m = { l: 44, r: 12, t: 12, b: 28 };
  const x = (i) => m.l + (labels.length === 1 ? 0 : (i * (w - m.l - m.r)) / (labels.length - 1));
  const y = (v) => h - m.b - (v / yMax) * (h - m.t - m.b);
  let s = axisY(m.l, w - m.r, y, yMax, yTicks, (t) => `${t}${unit}`);
  refLines.forEach((r) => { s += `<line x1="${m.l}" x2="${w - m.r}" y1="${y(r.v)}" y2="${y(r.v)}" stroke="${r.color || "var(--g7)"}" stroke-dasharray="5 4"/><text x="${w - m.r}" y="${y(r.v) - 5}" text-anchor="end">${esc(r.label)}</text>`; });
  s += `<line class="base" x1="${m.l}" x2="${w - m.r}" y1="${h - m.b}" y2="${h - m.b}" stroke="var(--g7)" stroke-width="1.5"/>`;
  labels.forEach((l, i) => { if (l !== "" && (i % xEvery === 0 || i === labels.length - 1)) s += `<text x="${x(i)}" y="${h - 8}" text-anchor="middle">${esc(l)}</text>`; });
  series.forEach((sr) => {
    const pts = sr.values.map((v, i) => (v == null ? null : [x(i), y(v)]));
    let d = "", pen = false;
    pts.forEach((p) => { if (!p) { pen = false; return; } d += `${pen ? "L" : "M"}${p[0].toFixed(1)},${p[1].toFixed(1)}`; pen = true; });
    s += `<path d="${d}" fill="none" stroke="${sr.color}" stroke-width="${sr.width || 2.5}" ${sr.dash ? `stroke-dasharray="${sr.dash}"` : ""}/>`;
    if (sr.dots) pts.forEach((p) => { if (p) s += `<rect x="${p[0] - 3}" y="${p[1] - 3}" width="6" height="6" fill="${sr.color}"/>`; });
  });
  return svgEl(w, h, s, label);
}
function barChart({ w = 640, h = 260, labels, stacks, yMax, yTicks, label, unit = "", highlight = -1, refLine, xEvery = 1, valueLabels = false }) {
  const m = { l: 52, r: 12, t: 16, b: 30 };
  const bw = (w - m.l - m.r) / labels.length;
  const y = (v) => h - m.b - (v / yMax) * (h - m.t - m.b);
  let s = axisY(m.l, w - m.r, y, yMax, yTicks, (t) => `${t >= 1000 ? `${t / 1000}k` : t}${unit}`);
  labels.forEach((l, i) => {
    let acc = 0;
    stacks.forEach((st) => {
      const v = st.values[i] || 0; if (!v) return;
      const y0 = y(acc), y1 = y(acc + v); acc += v;
      const fill = typeof st.color === "function" ? st.color(i, v) : st.color;
      s += `<rect x="${m.l + i * bw + bw * 0.18}" y="${y1}" width="${bw * 0.64}" height="${Math.max(0, y0 - y1)}" fill="${fill}" stroke="var(--g7)" stroke-width="${i === highlight ? 2.5 : 1}"/>`;
    });
    if (valueLabels) s += `<text x="${m.l + i * bw + bw / 2}" y="${y(acc) - 6}" text-anchor="middle" style="fill:var(--g7);font-weight:600">${fmt(acc)}</text>`;
    if (i % xEvery === 0) s += `<text x="${m.l + i * bw + bw / 2}" y="${h - 9}" text-anchor="middle" ${i === highlight ? 'style="fill:var(--blue-ink);font-weight:700"' : ""}>${esc(l)}</text>`;
  });
  if (refLine) s += `<line x1="${m.l}" x2="${w - m.r}" y1="${y(refLine.v)}" y2="${y(refLine.v)}" stroke="var(--blue)" stroke-width="2" stroke-dasharray="6 4"/><text x="${w - m.r}" y="${y(refLine.v) - 6}" text-anchor="end" style="fill:var(--blue-ink)">${esc(refLine.label)}</text>`;
  s += `<line x1="${m.l}" x2="${w - m.r}" y1="${h - m.b}" y2="${h - m.b}" stroke="var(--g7)" stroke-width="1.5"/>`;
  return svgEl(w, h, s, label);
}
const legend = (items) => `<div class="legend">${items.map(([c, t, box]) => `<span><i class="${box ? "box" : ""}" style="--k:${c};${box ? `background:${c}` : ""}"></i>${esc(t)}</span>`).join("")}</div>`;
const sheet = (title, note, body, id = "") => `<section class="sheet" ${id ? `id="${id}"` : ""}><div class="sheet-head"><h2>${title}</h2>${note ? `<span class="note">${note}</span>` : ""}</div><div class="sheet-body">${body}</div></section>`;
const errorBox = (e) => `<div class="sheet"><div class="error"><b>Couldn't read the backend output</b>${esc(e.message)}<div class="small muted" style="margin-top:8px">Run the pipeline (python run_pipeline.py) and reload.</div></div></div>`;
const dayName = (iso) => new Date(`${iso}T00:00:00`).toLocaleDateString("en-GB", { weekday: "short" });
const dayLong = (iso) => new Date(`${iso}T00:00:00`).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" });
const dd = (iso) => new Date(`${iso}T00:00:00`).getDate();

/* ======================================================== FORECAST */
const F = { sel: 0, days: [] };

function renderForecast(data) {
  F.days = data.days;
  const days = data.days, v1 = days.slice(0, 7), v2 = days.slice(7);
  const rng = (a) => `${fmt(Math.min(...a.map((d) => d.aqi_forecast)))}–${fmt(Math.max(...a.map((d) => d.aqi_forecast)))}`;
  const cats = (a) => [...new Set(a.map((d) => d.aqi_category))].join(" / ");
  const last = data.latest || data.history[data.history.length - 1];
  const today = todayISO();
  F.today = today;
  const yMax = 300, pct = (v) => Math.min(100, (v / yMax) * 100);
  const lines = [50, 100, 200, 300];

  const cells = days.map((d, i) => {
    const c = CATS[d.aqi_category] || CATS.Moderate;
    return `<button class="day ${i >= 7 ? "guide" : ""} ${i === 7 ? "seam" : ""} ${d.date < today ? "past" : ""}" type="button" data-i="${i}" aria-pressed="false"
      aria-label="${dayLong(d.date)}: AQI ${fmt(d.aqi_forecast)}, ${d.aqi_category}, range ${fmt(d.aqi_low80)} to ${fmt(d.aqi_high80)}">
      <span class="whisker" style="bottom:${pct(d.aqi_low80)}%;height:${pct(d.aqi_high80) - pct(d.aqi_low80)}%"></span>
      <span class="bar" style="position:absolute;left:18%;right:18%;bottom:0;margin:0;height:${pct(d.aqi_forecast)}%;--fill:${c.fill}"></span>
      <span class="val" style="bottom:calc(${pct(d.aqi_high80)}% + 6px)">${fmt(d.aqi_forecast)}</span></button>`;
  }).join("");

  $("#view-forecast").innerHTML = `
  <div class="hero">
    <div class="hero-day">
      <div><h1 id="forecast-title"></h1><p class="sub" id="f-sub"></p></div>
      <div class="numeral" id="f-num"></div>
      <div class="cat-plane"><div class="swatch" id="f-swatch"></div>
        <div class="facts" id="f-facts"></div></div>
      <div class="day-step">
        <button class="btn" type="button" id="f-prev" aria-label="Previous day">${ARROW_L} Prev</button>
        <button class="btn" type="button" id="f-next" aria-label="Next day">Next ${ARROW_R}</button>
        <span class="small muted">or use the arrow keys</span>
      </div>
    </div>
    <div class="cells-wrap">
      <div class="cells-top"><h2>15 days · one scale, 0–300</h2><span class="small muted">Bar = calibrated AQI · whisker = 80 % range</span></div>
      <div class="cells" id="f-cells">
        <div class="scale">${lines.map((t) => `<span style="top:${100 - pct(t)}%">${t}</span>`).join("")}<span style="top:100%">0</span></div>
        ${lines.map((t) => `<div class="band-line ${t === 100 || t === 200 ? "major" : ""}" style="top:${100 - pct(t)}%"></div>`).join("")}
        ${cells}
      </div>
      <div class="day-labels"><span></span>${days.map((d) => `<span class="${d.date < today ? "past" : ""} ${d.date === today ? "today" : ""}"${d.date === today ? ' title="Today"' : ""}><b>${dd(d.date)}</b>${d.date === today ? `<span class="wk-full">Today</span><span class="wk-short">${dayName(d.date)}</span>` : dayName(d.date)}</span>`).join("")}</div>
      <div class="halves"><span></span><div><b>Validated</b> · days 1–7 · tested with real weather forecasts</div><div><b>Seasonal guidance</b> · days 8–15 · hatched</div></div>
    </div>
  </div>
  <div class="readouts">
    <div class="readout"><span class="v">${rng(v1)}</span><span class="t">Days 1–7 · ${esc(cats(v1))}</span><span class="d">${dayLong(v1[0].date)} – ${dayLong(v1[6].date)}</span></div>
    <div class="readout"><span class="v">${rng(v2)}</span><span class="t">Days 8–15 · ${esc(cats(v2))}</span><span class="d">${dayLong(v2[0].date)} – ${dayLong(v2[v2.length - 1].date)}</span></div>
    <div class="readout"><span class="v">${fmt(last?.aqi)}</span><span class="t">Latest CPCB reading · ${esc(last?.category || last?.aqi_category || "")}</span><span class="d">Bapunagar · ${esc(latestLine(data.latest))}</span></div>
  </div>
  ${sheet("Observed and forecast AQI", "CPCB Bapunagar, last 45 days → next 15 days", `<div id="f-timeline"></div>`)}
  ${sheet("Day by day", esc(isoToText(data.calibration || "")), `<div class="table-wrap" id="f-table"></div>`)}
  <div class="split">${sheet("How reliable is it?", "Error against CPCB ground AQI, 2026", `<div id="f-skill"></div>`)}
  ${sheet("How the forecast is made", "Two stages", `<div class="prose small" id="f-how"></div>`)}</div>`;

  // timeline: observed history + forecast band
  // x is proportional to calendar time: one day = one equal step, gaps in the record stay visible
  const hist = data.history, DAY = 86400000, t = (iso) => new Date(`${iso}T00:00:00`).getTime();
  const t0 = t(hist[0].date), t1 = t(days[days.length - 1].date), w = 1200, h = 300, m = { l: 44, r: 16, t: 14, b: 30 };
  const xd = (iso) => m.l + ((t(iso) - t0) / (t1 - t0)) * (w - m.l - m.r), y = (v) => h - m.b - (Math.min(v, yMax) / yMax) * (h - m.t - m.b);
  let s = axisY(m.l, w - m.r, y, yMax, [0, 50, 100, 200, 300]);
  const lastObs = hist[hist.length - 1], xNow = xd(lastObs.date);
  const band = days.map((d) => `${xd(d.date)},${y(d.aqi_high80)}`).join(" ") + " " + days.slice().reverse().map((d) => `${xd(d.date)},${y(d.aqi_low80)}`).join(" ");
  s += `<polygon points="${band}" fill="var(--blue-wash)" stroke="none"/>`;
  s += `<line x1="${xNow}" x2="${xNow}" y1="${m.t}" y2="${h - m.b}" stroke="var(--g7)" stroke-width="1.5"/><text x="${xNow - 6}" y="${m.t + 10}" text-anchor="end" style="fill:var(--g7)">observed</text><text x="${xNow + 6}" y="${m.t + 10}" style="fill:var(--blue-ink)">forecast</text>`;
  const seamX = (xd(days[6].date) + xd(days[7].date)) / 2;
  s += `<line x1="${seamX}" x2="${seamX}" y1="${m.t + 18}" y2="${h - m.b}" stroke="var(--g7)" stroke-dasharray="4 4"/>`;
  let d1 = "", prev = null;
  hist.forEach((p) => { const gap = prev && t(p.date) - t(prev) > DAY; d1 += `${!prev || gap ? "M" : "L"}${xd(p.date).toFixed(1)},${y(p.aqi).toFixed(1)}`; prev = p.date; });
  s += `<path d="${d1}" fill="none" stroke="var(--g7)" stroke-width="2"/>`;
  hist.forEach((p) => { s += `<rect x="${xd(p.date) - 3}" y="${y(p.aqi) - 3}" width="6" height="6" fill="${p.source === "live" ? "var(--blue)" : "var(--g7)"}"/>`; });
  let d2 = ""; days.forEach((d, i) => { d2 += `${i ? "L" : "M"}${xd(d.date).toFixed(1)},${y(d.aqi_forecast).toFixed(1)}`; });
  s += `<path d="${d2}" fill="none" stroke="var(--blue)" stroke-width="3"/>`;
  for (let tt = t0; tt <= t1; tt += 5 * DAY) { const dt = new Date(tt); s += `<text x="${m.l + ((tt - t0) / (t1 - t0)) * (w - m.l - m.r)}" y="${h - 9}" text-anchor="middle">${dt.getDate()} ${dt.toLocaleDateString("en-GB", { month: "short" })}</text>`; }
  s += `<line x1="${m.l}" x2="${w - m.r}" y1="${h - m.b}" y2="${h - m.b}" stroke="var(--g7)" stroke-width="1.5"/>`;
  $("#f-timeline").innerHTML = svgEl(w, h, s, "Observed CPCB AQI for the last 45 days followed by the 15-day calibrated forecast with its 80 percent range") +
    legend([["var(--g7)", "CPCB ground AQI (station archive)"], ["var(--blue)", "CPCB live feed", true], ["var(--blue)", "Calibrated forecast"], ["var(--blue-wash)", "80 % range", true]]);

  // table
  $("#f-table").innerHTML = `<table><thead><tr><th>Date</th><th class="num hide-sm">Day</th><th class="num">AQI</th><th class="num hide-sm">80 % range</th><th>Category</th><th class="num hide-sm">PM2.5 µg/m³</th><th class="num hide-sm">Temp °C</th><th class="num hide-sm">RH %</th><th class="num hide-sm">Wind m/s</th><th class="num hide-sm">Rain mm</th><th class="hide-sm">Confidence</th></tr></thead><tbody>
    ${days.map((d, i) => `<tr data-i="${i}" class="${i >= 7 ? "guide" : ""} ${i === 7 ? "seam" : ""}"><td>${dayLong(d.date)}${d.date < today ? " (past)" : ""}</td><td class="num hide-sm">${d.horizon_days}</td><td class="num"><b>${fmt(d.aqi_forecast)}</b></td><td class="num hide-sm">${fmt(d.aqi_low80)}–${fmt(d.aqi_high80)}</td><td>${chip(d.aqi_category)}</td><td class="num hide-sm">${fmt(d.pm2_5_forecast)}</td><td class="num hide-sm">${fmt(d.wx_temp_mean, 1)}</td><td class="num hide-sm">${fmt(d.wx_rh_mean)}</td><td class="num hide-sm">${fmt(d.wx_wind_mean, 1)}</td><td class="num hide-sm">${fmt(d.wx_precip_sum, 1)}</td><td class="hide-sm">${i < 7 ? "Validated" : "Seasonal guidance"}</td></tr>`).join("")}</tbody></table>`;

  // skill
  const live = data.skill.find((s) => s.model === "latency_0d") || data.skill[0];
  if (live) {
    const rows = live.by_h;
    $("#f-skill").innerHTML = barChart({ w: 620, h: 240, labels: rows.map((r) => `Day ${r.h}`), yMax: 50, yTicks: [0, 10, 20, 30, 40, 50],
      stacks: [{ values: rows.map((r) => r.MOS_MAE_real_NWP), color: "var(--blue)" }], valueLabels: true, label: "Average error of the calibrated forecast by day ahead" }) +
      `<p class="small muted" style="margin-top:10px">Average error (AQI points) of the calibrated forecast, tested on 2026 with the weather forecasts that were actually issued. Without calibration the error was ${fmt(Math.min(...rows.map((r) => r.raw_stage1_MAE_real_NWP)))}–${fmt(Math.max(...rows.map((r) => r.raw_stage1_MAE_real_NWP)))}. The CPCB category is right on about ${fmt(100 * rows.reduce((a, r) => a + r.MOS_cat_acc_real_NWP, 0) / rows.length)} % of days. Sudden spikes are not predicted.</p>`;
  }
  $("#f-how").innerHTML = `<p><b>Stage 1 · forecaster.</b> Fifteen LightGBM models, one per day ahead, learn how weather, season and recent pollution move AQI from 4.4 years of CAMS atmospheric data and ERA5 weather. For the forecast they use the 16-day ECMWF/GFS weather forecast.</p>
    <p><b>Stage 2 · calibration to CPCB.</b> The stage-1 output is corrected to the AQI that CPCB actually measures at Bapunagar (9.8 km from Bhayli), using the latest ground readings. Live data from data.gov.in is used when available; otherwise the station archive.</p>
    <p class="muted">Current run: ${esc(isoToText(data.calibration || "–"))}. Forecast file written ${esc(stamp(data.generated_at))}.</p>`;

  const sel = (i) => selectDay(Math.max(0, Math.min(days.length - 1, i)));
  $("#f-cells").addEventListener("click", (e) => { const b = e.target.closest(".day"); if (b) sel(+b.dataset.i); });
  $("#f-table").addEventListener("click", (e) => { const r = e.target.closest("tr[data-i]"); if (r) sel(+r.dataset.i); });
  $("#f-prev").onclick = () => sel(F.sel - 1);
  $("#f-next").onclick = () => sel(F.sel + 1);
  // open on tomorrow (the next day ahead); if the run is older, the first day not yet past
  const tomorrow = new Date(Date.now() + 86400000);
  const tISO = `${tomorrow.getFullYear()}-${String(tomorrow.getMonth() + 1).padStart(2, "0")}-${String(tomorrow.getDate()).padStart(2, "0")}`;
  let start = days.findIndex((d) => d.date === tISO);
  if (start < 0) start = Math.max(0, days.findIndex((d) => d.date >= today));
  selectDay(start);
  const tl = $("#f-timeline .scroll-x"); if (tl) tl.scrollLeft = tl.scrollWidth;
}

function selectDay(i) {
  F.sel = i;
  const d = F.days[i];
  const c = CATS[d.aqi_category] || CATS.Moderate;
  $("#forecast-title").textContent = dayLong(d.date);
  const tmr = new Date(new Date(`${F.today}T00:00:00`).getTime() + 86400000);
  const tmrISO = `${tmr.getFullYear()}-${String(tmr.getMonth() + 1).padStart(2, "0")}-${String(tmr.getDate()).padStart(2, "0")}`;
  const rel = d.date === F.today ? "Today · " : d.date === tmrISO ? "Tomorrow · " : d.date < F.today ? "Past day · " : "";
  $("#f-sub").textContent = `${rel}Day ${d.horizon_days} of 15 · ${i < 7 ? "validated forecast" : "seasonal guidance"}`;
  buildNumeral($("#f-num"), d.aqi_forecast, `Forecast AQI ${fmt(d.aqi_forecast)}, ${d.aqi_category}`);
  const sw = $("#f-swatch");
  sw.textContent = d.aqi_category; sw.style.background = c.fill; sw.style.color = c.ink;
  $("#f-facts").innerHTML = `<span><b>80 % range</b> ${fmt(d.aqi_low80)}–${fmt(d.aqi_high80)}</span>
    <span><b>PM2.5</b> ${fmt(d.pm2_5_forecast)} µg/m³ · ${esc(d.pm2_5_category)}</span>
    <span class="muted">${fmt(d.wx_temp_mean, 1)} °C · RH ${fmt(d.wx_rh_mean)} % · wind ${fmt(d.wx_wind_mean, 1)} m/s · rain ${fmt(d.wx_precip_sum, 1)} mm</span>`;
  document.querySelectorAll("#f-cells .day").forEach((b) => b.setAttribute("aria-pressed", String(+b.dataset.i === i)));
  document.querySelectorAll("#f-table tr[data-i]").forEach((r) => r.classList.toggle("sel", +r.dataset.i === i));
  $("#f-prev").disabled = i === 0; $("#f-next").disabled = i === F.days.length - 1;
}

/* ======================================================== LIVE */
async function loadLive(refresh = false) {
  const btn = $("#l-refresh");
  if (btn) { btn.disabled = true; btn.textContent = "Contacting data.gov.in…"; }
  try { renderLive(await api(`/api/live${refresh ? "?refresh=1" : ""}`)); }
  catch (e) { $("#view-live").innerHTML = errorBox(e); }
}

function renderLive(data) {
  const S = Object.fromEntries(data.sources.map((s) => [s.id, s]));
  const st = S.cpcb_datagov || {}, arch = S.cpcb_openaq_archive || {};
  const rd = st.reading;
  const stateLbl = { live: "Live", fallback: "Last logged", archive: "Archive", unavailable: "Unavailable", not_configured: "Not configured" };
  const stateCls = { live: "live", fallback: "fallback", archive: "archive", unavailable: "off", not_configured: "off" };
  const pols = (rd?.pollutants || []).filter((p) => p.subindex_avg != null).sort((a, b) => b.subindex_avg - a.subindex_avg);

  let notice = "";
  if (st.status === "live") notice = `<div class="notice"><span>Fetched from data.gov.in at <b>${esc(stamp(st.fetched_at))}</b> using the ${rd.key_type === "own" ? "team's API key" : "public demo key"}. Values are 24-hour CPCB sub-indices.</span></div>`;
  else if (st.status === "fallback") notice = `<div class="notice warn"><span><b>The data.gov.in feed didn't answer.</b> Showing the last reading the backend logged (${esc(stamp(rd?.last_update))}). Check the connection and fetch again.</span></div>`;
  else notice = `<div class="notice warn"><span><b>No live reading available.</b> The feed is unreachable and no reading has been logged yet. Run <code>python 06_forecast/forecast_next_15_days.py --refresh</code> once online.</span></div>`;

  const ad = arch.days || [];
  const map = (() => {
    const box = { la0: 22.25, la1: 22.36, lo0: 73.06, lo1: 73.26 }, W = 560, H = 330;
    const X = (lo) => ((lo - box.lo0) / (box.lo1 - box.lo0)) * W, Y = (la) => H - ((la - box.la0) / (box.la1 - box.la0)) * H;
    let s = `<rect width="${W}" height="${H}" fill="var(--g0)"/>`;
    for (let lo = 73.06; lo <= 73.261; lo += 0.02) s += `<line x1="${X(lo)}" x2="${X(lo)}" y1="0" y2="${H}" stroke="var(--g2)"/>`;
    for (let la = 22.25; la <= 22.361; la += 0.01) s += `<line x1="0" x2="${W}" y1="${Y(la)}" y2="${Y(la)}" stroke="var(--g2)"/>`;
    const b = [X(73.127), Y(22.2905)], p = [X(73.216285), Y(22.320153)];
    s += `<line x1="${b[0]}" y1="${b[1]}" x2="${p[0]}" y2="${p[1]}" stroke="var(--blue)" stroke-width="2.5"/>`;
    s += `<text x="${(b[0] + p[0]) / 2}" y="${(b[1] + p[1]) / 2 - 10}" text-anchor="middle" style="fill:var(--blue-ink);font-weight:600">9.8 km</text>`;
    s += `<rect x="${b[0] - 7}" y="${b[1] - 7}" width="14" height="14" fill="var(--g7)"/><text x="${b[0]}" y="${b[1] + 26}" text-anchor="middle" style="font-weight:600">Bhayli · forecast point</text>`;
    s += `<rect x="${p[0] - 7}" y="${p[1] - 7}" width="14" height="14" fill="var(--blue)"/><text x="${p[0]}" y="${p[1] - 16}" text-anchor="middle" style="font-weight:600">CPCB Bapunagar</text>`;
    s += `<text x="8" y="${H - 8}">Grid 0.02° × 0.01° · north up</text>`;
    return `<svg class="map" viewBox="0 0 ${W} ${H}" role="img" aria-label="Map: Bhayli forecast point and the CPCB Bapunagar station, 9.8 km apart">${s}</svg>`;
  })();

  $("#view-live").innerHTML = `
  <div class="page-head"><div><h1 id="live-title">Live stations</h1><p>Real-time readings straight from the source. The forecast's calibration uses this station.</p></div>
    <button class="btn primary" type="button" id="l-refresh">Fetch latest reading ${SLASH}</button></div>
  <section class="sheet station">
    <div class="station-main">
      <div><h2 style="font-size:22px">${esc(st.station || "CPCB Bapunagar")}</h2><p class="small muted">${esc(st.provider || "")}</p></div>
      <div style="display:flex;gap:10px;align-items:center"><span class="state ${stateCls[st.status] || "off"}">${stateLbl[st.status] || "Unknown"}</span><span class="small muted">Updated ${esc(stamp(rd?.last_update))}</span></div>
      <div class="numeral" id="l-num"></div>
      <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">${chip(rd?.category)}<span class="small">Led by <b>${esc(POL_NAMES[rd?.prominent] || rd?.prominent || "–")}</b></span></div>
      ${notice}
    </div>
    <div class="sheet-body">
      <div class="cells-top"><h2 style="font-size:18px;text-transform:uppercase;letter-spacing:.06em;color:var(--g7)">Pollutant sub-indices</h2><span class="small muted">0–500 CPCB scale · AQI = the highest</span></div>
      ${pols.length ? pols.map((p, i) => `<div class="pol ${i === 0 ? "top" : ""}"><span class="name">${esc(POL_NAMES[p.pollutant] || p.pollutant)}</span>
        <span class="trackwrap"><span class="track" style="position:absolute;inset:0"></span><span class="fill" style="position:absolute;left:0;top:3px;height:10px;width:${Math.min(100, p.subindex_avg / 5)}%"></span></span>
        <span class="n">${fmt(p.subindex_avg)}</span></div>`).join("") : `<p class="muted">No pollutant readings.</p>`}
      <p class="small muted" style="margin-top:12px">Range over the last 24 hours shown by CPCB: ${pols.map((p) => `${esc(POL_NAMES[p.pollutant] || p.pollutant)} ${fmt(p.subindex_min)}–${fmt(p.subindex_max)}`).join(" · ")}</p>
    </div>
  </section>
  <div class="split">
    ${sheet("Last 30 days at Bapunagar", `Station archive · up to ${arch.last_date ? dayLong(arch.last_date) : "–"}`, ad.length ? barChart({ w: 640, h: 260, labels: ad.map((d) => dd(d.date)), yMax: 350, yTicks: [0, 50, 100, 200, 300], xEvery: 3,
        stacks: [{ values: ad.map((d) => d.aqi), color: (i) => (CATS[ad[i].aqi_category] || CATS.Moderate).fill }], label: "Daily CPCB AQI at Bapunagar for the last 30 archived days" }) +
        `<p class="small muted" style="margin-top:8px">Daily AQI recomputed from CPCB hourly data (OpenAQ public archive, about 4 days behind real time). Colour = CPCB category.</p>
        <div class="table-wrap" style="margin-top:16px"><table><thead><tr><th>Date</th><th class="num">AQI</th><th>Category</th><th class="hide-sm">Led by</th><th class="num hide-sm">PM2.5</th><th class="num hide-sm">PM10</th></tr></thead><tbody>
        ${ad.slice(-10).reverse().map((d) => `<tr><td>${dayLong(d.date)}</td><td class="num"><b>${fmt(d.aqi)}</b></td><td>${chip(d.aqi_category)}</td><td class="hide-sm">${esc(POL_NAMES[d.prominent_pollutant] || d.prominent_pollutant || "–")}</td><td class="num hide-sm">${fmt(d.pm2_5)}</td><td class="num hide-sm">${fmt(d.pm10)}</td></tr>`).join("")}</tbody></table></div>` : `<p class="muted">No archived days yet.</p>`)}
    ${sheet("Where the readings come from", "Bhayli is 9.8 km from the station", map + `<div class="sources-list" style="margin-top:16px">${data.sources.map((s) => `<div class="src"><div><h3>${esc(s.name)}</h3><p>${esc(s.provider)}${s.station ? ` · ${esc(s.station)}` : ""}</p>
      ${s.status === "not_configured" ? `<p>Ready for the team's API: add its URL and field names to <code>config/sources.json</code> and set <code>enabled</code> to true.</p>` : ""}
      ${s.note ? `<p>${esc(s.note)}</p>` : ""}${s.error && s.status !== "live" ? `<p>Feed status: ${esc(s.error)}</p>` : ""}</div>
      <span class="state ${stateCls[s.status] || "off"}">${stateLbl[s.status] || esc(s.status)}</span></div>`).join("")}</div>`)}
  </div>`;
  buildNumeral($("#l-num"), rd?.aqi, `Current AQI ${fmt(rd?.aqi)}`);
  $("#l-refresh").onclick = () => loadLive(true);
}

/* ======================================================== DRIVERS */
function renderDrivers(D) {
  const ev = D.evidence, gs = ev.ground_signature, rr = ev.rera_user_file, gr = ev.gujrera_team_file, vh = ev.vehicles, ri = ev.roads_industry, lc = ev.land_cover, bn = ev.burning;
  const area = D.rera_by_area, act = D.rera_active.filter((r, i) => i % 3 === 0);
  const ms = D.monthly_signature.filter((r) => r.date !== 1);
  const veh = D.vehicles, share = D.fuel_share;
  const fires = D.fires;
  const remedies = [
    ["Construction dust", "Strong", `Bhayli is #${rr.bhayli_rank_by_area} by projects (${rr.bhayli_projects}); PM10/PM2.5 ≈ ${gs.median_pm10_to_pm25_ratio}; PM10 above 100 µg/m³ on ${gs.days_pm10_above_naaqs_100} of ${gs.days_with_pm10} days`, "Feb–May, Oct–Nov", "Dust barriers and covering, water sprinkling, wheel-wash, enforce construction dust rules"],
    ["Road dust & traffic", "Strong", `CO leads the AQI on ${gs.prominent_pollutant_days.co} days; peaks at 7–9 am and ${gs.pm10_peak_hours.slice().sort()[0]}–${gs.pm10_peak_hours.slice().sort().pop()} h; registrations ${vh.annualised_total_2017.toLocaleString("en-IN")} → ${vh.annualised_total_2025.toLocaleString("en-IN")}/yr`, "Rush hours, winter", "Mechanical sweeping, paved shoulders, signal timing, public transport, faster EV uptake"],
    ["Winter stagnation", "Strong", `PM2.5 above 60 µg/m³ on ${gs.days_pm25_above_naaqs_60} days, Oct–Apr`, "Oct–Apr nights", "Forecast-triggered measures, e.g. pause dusty works on forecast Poor days"],
    ["Open & waste burning", "Medium", `Regional fires peak in Mar–May (100 km); local burning can't be measured from Bhuvan`, "Mar–May", "Waste-collection coverage, burning enforcement; field data needed"],
    ["Industry", "Moderate", `${ri.industrial_polygons_within_10km} industrial sites within 10 km; ground SO₂ is low`, "Year round", "Not a primary local driver on current evidence"],
    ["Green cover", "Context", `City trees ${lc.tree_share_2017_pct ?? lc["tree_share_2017_%"]} → ${lc["tree_share_2026_%"]} %; built-up ${lc["built_share_2017_%"]} → ${lc["built_share_2026_%"]} %`, "–", "Green buffers along major roads and around construction sites"],
  ];
  $("#view-drivers").innerHTML = `
  <div class="page-head"><div><h1 id="drivers-title">Drivers &amp; hotspots</h1><p>What pollutes Bhayli's air, for the Environmental Remedy module. These factors were also tested as forecast inputs; none improved accuracy, so they guide remedies rather than the forecast.</p></div></div>
  ${sheet("Sources and candidate remedies", "Evidence from CPCB, GujRERA, Vahan, OpenStreetMap, ISRO Bhuvan, Earth Engine", `<div class="table-wrap"><table class="stack"><thead><tr><th>Source</th><th>Evidence</th><th>What the data shows</th><th>When</th><th>Candidate remedies</th></tr></thead><tbody>
    ${remedies.map((r) => `<tr><td><b>${r[0]}</b></td><td data-k="Evidence">${r[1]}</td><td data-k="Data">${esc(r[2])}</td><td data-k="When">${r[3]}</td><td data-k="Remedies">${r[4]}</td></tr>`).join("")}</tbody></table></div>`)}
  <div class="split">
    ${sheet("Construction: projects by area", `Team GujRERA file · ${rr.projects} projects`, barChart({ w: 640, h: 280, labels: area.map((a) => a.Area), yMax: 60, yTicks: [0, 20, 40, 60],
      stacks: [{ values: area.map((a) => a.count), color: (i) => (area[i].Area === "Bhayli" ? "var(--blue)" : "var(--g3)") }], highlight: area.findIndex((a) => a.Area === "Bhayli"), valueLabels: true, label: "GujRERA projects by area, Bhayli highlighted" }) +
      `<p class="small muted" style="margin-top:8px">Bhayli leads with ${rr.bhayli_projects} projects (${rr["bhayli_share_%"]} % of the city). In the 2017–2026 list, PIN ${"391410"} is #${gr.pin_391410_rank} with ${gr.pin_391410_projects} projects.</p>`)}
    ${sheet("Active construction in Bhayli", "Projects under construction each month", lineChart({ w: 640, h: 280, labels: act.map((r) => (r.month.slice(5) === "01" ? r.month.slice(0, 4) : "")), yMax: 140, yTicks: [0, 35, 70, 105, 140], xEvery: 1,
      series: [{ values: act.map((r) => r.active_bhayli_391410), color: "var(--blue)", dots: true }], label: "Active GujRERA projects in Bhayli by month" }) +
      `<p class="small muted" style="margin-top:8px">${gr.active_bhayli_2017_01} active in Jan 2017, ${gr.active_bhayli_2026_12} in Dec 2026: rising again since 2024 while the city total falls. Bhayli holds ${gr["bhayli_share_of_city_active_2026_%"]} % of the city's active projects.</p>`)}
  </div>
  <div class="split">
    ${sheet("When pollution peaks in a day", "CPCB Bapunagar, 2026 hourly means", lineChart({ w: 640, h: 260, labels: D.diurnal.map((r) => r.hour), yMax: 140, yTicks: [0, 35, 70, 105, 140], xEvery: 3,
      series: [{ values: D.diurnal.map((r) => r.pm10), color: "var(--g7)" }, { values: D.diurnal.map((r) => r.pm2_5), color: "var(--blue)" }, { values: D.diurnal.map((r) => r.no2 * 4), color: "var(--g4)", dash: "6 4" }], label: "Average PM10, PM2.5 and NO2 by hour of day" }) +
      legend([["var(--g7)", "PM10 µg/m³"], ["var(--blue)", "PM2.5 µg/m³"], ["var(--g4)", "NO₂ × 4 (shape only)"]]) + `<p class="small muted" style="margin-top:8px">Morning (7–9 am) and late-evening (8–10 pm) peaks: traffic plus the shallow night-time mixing layer.</p>`)}
    ${sheet("Dust signature by month", "PM10 ÷ PM2.5 · above 2 = coarse dust dominates", barChart({ w: 640, h: 260, labels: ms.map((r) => ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][r.date]), yMax: 3, yTicks: [0, 1, 2, 3],
      stacks: [{ values: ms.map((r) => r.pm_ratio), color: (i, v) => (v > 2 ? "var(--g7)" : "var(--g3)") }], refLine: { v: 2, label: "2.0 · dust-led above" }, label: "PM10 to PM2.5 ratio by month" }) +
      `<p class="small muted" style="margin-top:8px">Median ratio ${gs.median_pm10_to_pm25_ratio}; dust-led from April to September (construction, roads, soil). January has only 2 days and is left out.</p>`)}
  </div>
  <div class="split">
    ${sheet("Traffic: new vehicles per year", "Vadodara RTO GJ6 · 2026 annualised from Jan–Sep", barChart({ w: 640, h: 270, labels: veh.map((r) => r.date), yMax: 160000, yTicks: [0, 40000, 80000, 120000, 160000],
      stacks: ["Petrol", "Diesel", "CNG", "Electric", "Hybrid"].map((k, j) => ({ values: veh.map((r) => r[k]), color: ["var(--g2)", "var(--g6)", "var(--g4)", "var(--blue)", "var(--g3)"][j] })), label: "New vehicle registrations by fuel and year" }) +
      legend([["var(--g2)", "Petrol", true], ["var(--g6)", "Diesel", true], ["var(--g4)", "CNG", true], ["var(--blue)", "Electric", true], ["var(--g3)", "Hybrid", true]]) +
      `<p class="small muted" style="margin-top:8px">EV share of new vehicles: ${vh["ev_share_2019_%"]} % (2019) → ${vh["ev_share_2022_%"]} % (2022) → ${vh["ev_share_2026_%"]} % (2026). Diesel ${vh["diesel_share_2017_%"]} % → ${vh["diesel_share_2026_%"]} %.</p>`)}
    ${sheet("Land use, Vadodara", "Dynamic World shares, %", lineChart({ w: 640, h: 270, labels: D.landcover.map((r) => r.year), yMax: 60, yTicks: [0, 15, 30, 45, 60], unit: "",
      series: [{ values: D.landcover.map((r) => r.dw_built_share), color: "var(--blue)", dots: true }, { values: D.landcover.map((r) => r.dw_crops_share), color: "var(--g4)", dash: "6 4" }, { values: D.landcover.map((r) => r.dw_trees_share), color: "var(--g7)" }], label: "Built-up, cropland and tree shares by year" }) +
      legend([["var(--blue)", "Built-up"], ["var(--g4)", "Cropland"], ["var(--g7)", "Trees"]]) + `<p class="small muted" style="margin-top:8px">Built-up ${lc["built_share_2017_%"]} → ${lc["built_share_2026_%"]} %, cropland ${lc["crop_share_2017_%"]} → ${lc["crop_share_2026_%"]} %. Night lights ${lc.nightlight_2017} → ${lc.nightlight_2025} (+60 %).</p>`)}
  </div>
  <div class="split three">
    ${sheet("Fires within 100 km", "ISRO Bhuvan · JPSS-1 VIIRS 375 m", barChart({ w: 420, h: 240, labels: fires.map((r) => String(r.date).slice(2)), yMax: 1600, yTicks: [0, 400, 800, 1200, 1600],
      stacks: [{ values: fires.map((r) => r.fires_within_100km), color: (i) => (fires[i].date >= 2025 ? "var(--g3)" : "var(--g5)") }], label: "Fire detections within 100 km of Bhayli per year" }) +
      `<p class="small muted" style="margin-top:8px">Within 25 km: ${fires.map((r) => r.fires_within_25km).join(", ")} (2019→2026). Bhuvan is a forest-fire product, so local crop and waste burning can't be measured; the lighter 2025–26 bars include non-forest fires the product added.</p>`)}
    ${sheet("Roads & industry near Bhayli", "OpenStreetMap", `<table><tbody>
      <tr><td>Road density within 3 km</td><td class="num"><b>${ri.road_density.within_3km.all_road_km_per_km2}</b> km/km²</td></tr>
      <tr><td>City average</td><td class="num">${ri.road_density.city_box_average.all_road_km_per_km2} km/km²</td></tr>
      <tr><td>Major roads within 3 km</td><td class="num">${ri.road_density.within_3km.major_road_km_per_km2} km/km²</td></tr>
      <tr><td>Industrial sites within 5 / 10 km</td><td class="num">${ri.industrial_polygons_within_5km} / <b>${ri.industrial_polygons_within_10km}</b></td></tr>
      <tr><td>Nearest industrial site</td><td class="num">${ri.nearest_industrial_km} km</td></tr></tbody></table>
      <p class="small muted" style="margin-top:10px">Named sites nearby: ${ri.nearest_named_industrial.map((n) => `${esc(n[0])} (${n[1]} km)`).join(", ")}.</p>`)}
    ${sheet("VMC civic works", "Awarded tenders by financial year", barChart({ w: 420, h: 240, labels: D.tenders.map((r) => r.financial_year), yMax: 150, yTicks: [0, 50, 100, 150],
      stacks: ["water", "drainage", "road", "building", "other"].map((k, j) => ({ values: D.tenders.map((r) => r[k]), color: ["var(--g4)", "var(--g6)", "var(--blue)", "var(--g3)", "var(--g2)"][j] })), label: "VMC awarded tenders by year and category" }) +
      legend([["var(--g4)", "Water", true], ["var(--g6)", "Drainage", true], ["var(--blue)", "Road", true], ["var(--g3)", "Building", true], ["var(--g2)", "Other", true]]) +
      `<p class="small muted" style="margin-top:8px">${ev.tenders.total} tenders; only ${ev.tenders.by_category.road} are road works. No award dates or values are published.</p>`)}
  </div>`;
}

/* ======================================================== DATA & EDA */
function renderData(D) {
  const kf = D.key_findings, gv = D.ground_validation;
  const tags = ["All", "CAMS", "ERA5", "IMD", "ISRO Bhuvan", "CPCB"];
  const s1 = D.stage1_test.filter((r) => r.target === "aqi" && (r.features === "AR+calendar+weather" || ["Persistence", "Climatology"].includes(r.model)));
  const s1u = [...new Map(s1.map((r) => [r.model, r])).values()].sort((a, b) => a.MAE - b.MAE);
  $("#view-data").innerHTML = `
  <div class="page-head"><div><h1 id="data-title">Data sources &amp; EDA</h1><p>Every dataset behind the forecast, why it was chosen, what was rejected, and what the exploratory analysis showed.</p></div></div>
  ${sheet("Datasets used", `${D.datasets.length} sources · Indian official sources wherever one exists`, `
    <div class="filters" role="group" aria-label="Filter datasets">${["All", "Indian official", "International"].map((t, i) => `<button class="filter" type="button" data-ds="${t}" aria-pressed="${i === 0}">${t}</button>`).join("")}</div>
    <div class="ds-head label"><span>Dataset</span><span>Provider</span><span>Role</span><span>Coverage</span><span></span></div>
    <div id="ds-list">${D.datasets.map((d) => `<details class="ds" data-origin="${esc(d.origin)}"><summary><span><b>${esc(d.name)}</b><br><span class="origin ${d.origin === "Indian official" ? "in" : ""}">${esc(d.origin)}</span></span><span class="small">${esc(d.provider)}</span><span class="small">${esc(d.role)}</span><span class="small muted">${esc(d.coverage)}${d.period ? `<br>${esc(d.period[0])} → ${esc(d.period[1])}` : ""}</span><span class="plus" aria-hidden="true"></span></summary>
      <div class="ds-body"><div><div class="label">Why it's legitimate</div><p>${esc(d.legitimacy)}</p></div><div><div class="label">Why this one</div><p>${esc(d.why)}</p></div><div><div class="label">Known limits</div><p>${esc(d.issue)}</p></div></div></details>`).join("")}</div>`)}
  ${sheet("Tested, replaced or rejected", "Every alternative that was tried or considered", `<div class="table-wrap"><table><thead><tr><th>Dataset or option</th><th>Outcome</th><th>Reason</th></tr></thead><tbody>
    ${D.rejected.map((r) => `<tr><td><b>${esc(r.name)}</b></td><td>${esc(r.status)}</td><td>${esc(r.reason)}</td></tr>`).join("")}</tbody></table></div>`)}
  <div class="split">
    ${sheet("Stage-1 accuracy, 2026 test year", "AQI, average over 15 days, observed weather", `<div class="table-wrap"><table><thead><tr><th>Model</th><th class="num">MAE</th><th class="num">R²</th><th class="num">Category correct</th></tr></thead><tbody>
      ${s1u.map((r) => `<tr class="${r.model === "LightGBM" ? "sel" : ""}"><td><b>${esc(r.model)}</b>${r.model === "LightGBM" ? " · selected" : ""}</td><td class="num">${fmt(r.MAE, 1)}</td><td class="num">${fmt(r.R2, 2)}</td><td class="num">${fmt(100 * r.cat_accuracy, 1)} %</td></tr>`).join("")}</tbody></table></div>
      <p class="small muted" style="margin-top:10px">MAE in AQI points; lower is better. Persistence = "tomorrow equals today"; climatology = the usual value for that time of year.</p>`)}
    ${sheet("Is the ground data trustworthy?", "CPCB Bapunagar vs the official bulletin", gv.computed_vs_bulletin ? `<div class="table-wrap"><table><tbody>
      <tr><td>Days compared</td><td class="num">${gv.computed_vs_bulletin.n_days}</td></tr>
      <tr><td>Correlation with CPCB bulletin</td><td class="num"><b>${gv.computed_vs_bulletin.pearson_r}</b></td></tr>
      <tr><td>Average difference</td><td class="num">${gv.computed_vs_bulletin.MAE} AQI</td></tr>
      <tr><td>Same category</td><td class="num">${gv.computed_vs_bulletin["same_category_%"]} %</td></tr>
      <tr><td>Ground PM10 vs CAMS</td><td class="num">${gv.cams_vs_ground["PM10 ug/m3"].ground_mean} vs ${gv.cams_vs_ground["PM10 ug/m3"].cams_mean} µg/m³</td></tr>
      <tr><td>Ground AQI vs CAMS (2026 mean)</td><td class="num">${gv.cams_vs_ground.AQI.ground_mean} vs ${gv.cams_vs_ground.AQI.cams_mean}</td></tr></tbody></table></div>
      <p class="small muted" style="margin-top:10px">CAMS gets the timing right but misses dust and local traffic, so the forecast is calibrated to this station.</p>` : `<p class="muted">Validation results not found.</p>`)}
  </div>
  ${sheet("Exploratory analysis", `${D.figures.length} charts · click to enlarge`, `
    <div class="filters" role="group" aria-label="Filter charts by dataset">${tags.map((t, i) => `<button class="filter" type="button" data-tag="${t}" aria-pressed="${i === 0}">${t}</button>`).join("")}</div>
    <div class="gallery" id="gallery">${D.figures.map((f, i) => `<figure class="fig" data-ds="${esc(f.dataset)}" style="margin:0">
      <button type="button" data-fig="${i}" aria-label="Enlarge: ${esc(f.title)}">${f.exists ? `<img src="${f.url}" alt="${esc(f.title)}" loading="lazy">` : `<div class="loading">Figure not generated yet</div>`}</button>
      <figcaption class="cap"><span class="tag">${esc(f.dataset)}</span><h3>${esc(f.title)}</h3><p>${esc(f.spread)}</p><p class="dec">→ ${esc(f.decision)}</p></figcaption></figure>`).join("")}</div>`)}
  <p class="small muted" style="margin-top:12px">${kf.climatology_corr_leave_one_year_out ? `Persistence beats a fair climatology (r ${kf.climatology_corr_leave_one_year_out}) only up to ${kf.persistence_beats_climatology_up_to_h} days ahead; beyond that the forecast relies on weather and season.` : ""}</p>`;

  const wire = (sel, attr, apply) => $(sel).addEventListener("click", (e) => {
    const b = e.target.closest(`[${attr}]`); if (!b) return;
    b.parentElement.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    apply(b.getAttribute(attr));
  });
  wire("#view-data .filters[aria-label='Filter datasets']", "data-ds", (t) => document.querySelectorAll("#ds-list details").forEach((d) => (d.hidden = t !== "All" && d.dataset.origin !== t)));
  wire("#view-data .filters[aria-label='Filter charts by dataset']", "data-tag", (t) => document.querySelectorAll("#gallery .fig").forEach((f) => (f.hidden = t !== "All" && !f.dataset.ds.includes(t))));
  $("#gallery").addEventListener("click", (e) => {
    const b = e.target.closest("[data-fig]"); if (!b) return;
    const f = D.figures[+b.dataset.fig]; if (!f.exists) return;
    const img = document.createElement("img"); img.src = f.url; img.alt = f.title;
    $("#zoom-media").replaceChildren(img); $("#zoom-title").textContent = f.title; $("#zoom-cap").textContent = `${f.dataset} · ${f.spread}`;
    $("#zoom").showModal();
  });
}

/* ======================================================== shell */
const LOADERS = {
  forecast: async () => renderForecast(await api("/api/forecast")),
  live: () => loadLive(false),
  drivers: async () => renderDrivers(await api("/api/drivers")),
  data: async () => renderData(await api("/api/data")),
};
async function show(view) {
  if (!LOADERS[view]) view = "forecast";
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("on", v.id === `view-${view}`));
  document.querySelectorAll(".tabs a").forEach((a) => (a.dataset.view === view ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
  if (!cache[view]) {
    cache[view] = true;
    try { await LOADERS[view](); } catch (e) { cache[view] = false; $(`#view-${view}`).innerHTML = errorBox(e); }
  }
  window.scrollTo({ top: 0 });
}

async function status() {
  try {
    const f = await api("/api/forecast");
    const L = f.latest;
    $("#status").innerHTML = `<span>Forecast from <b>${dayLong(f.issued_from)}</b></span><span><span class="dot ${L?.source === "live" ? "" : "warn"}"></span>CPCB <b>${fmt(L?.aqi)}</b> · ${esc(L?.source === "live" ? stampShort(L.logged_at) : L ? dayLong(L.date) : "–")}</span>`;
  } catch { $("#status").innerHTML = `<span><span class="dot warn"></span>Backend outputs unavailable</span>`; }
}

document.addEventListener("keydown", (e) => {
  if (!$("#view-forecast").classList.contains("on") || !F.days.length || e.target.closest("input, textarea, select")) return;
  if (e.key === "ArrowRight") { e.preventDefault(); selectDay(Math.min(F.days.length - 1, F.sel + 1)); }
  if (e.key === "ArrowLeft") { e.preventDefault(); selectDay(Math.max(0, F.sel - 1)); }
});
$("#zoom-close").onclick = () => $("#zoom").close();
$("#zoom").addEventListener("click", (e) => { if (e.target.id === "zoom") $("#zoom").close(); });
window.addEventListener("hashchange", () => show(location.hash.slice(1)));
show(location.hash.slice(1) || "forecast");
status();
