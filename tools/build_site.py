"""Build the static one-page console: past, current state, 12-hour forecast.

    python tools/build_site.py

Inputs
------
data/processed/sensor_clean.csv     cleaned 30-min series (4,656 rows)
data/raw/sensor_raw.csv             latest raw readings (context cards)
out/latest_forecast.json            forecasts from the final observation (evaluate.py)

Output
------
docs/index.html                     self-contained page: inline CSS + JS + data,
                                    no external request, opens by double-click.
"""

from __future__ import annotations

import csv
import json
import pathlib
from datetime import datetime

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "processed" / "sensor_clean.csv"
RAW = ROOT / "data" / "raw" / "sensor_raw.csv"
LATEST = ROOT / "out" / "latest_forecast.json"
METRICS = ROOT / "out" / "model_metrics.json"
OUT = ROOT / "docs" / "index.html"

threshold = 40.0


def read_series(path: pathlib.Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main() -> None:
    clean = read_series(CLEAN)
    raw = read_series(RAW)
    latest = json.loads(LATEST.read_text(encoding="utf-8"))
    metrics = json.loads(METRICS.read_text(encoding="utf-8"))["models"]

    ts = [r["timestamp"] for r in clean]
    moisture = [round(float(r["soil_moisture_pct"]), 2) for r in clean]

    last = clean[-1]
    last_raw = raw[-1]
    current = {
        "timestamp": last["timestamp"],
        "moisture_pct": round(float(last["soil_moisture_pct"]), 2),
        "soil_temp_c": round(float(last["soil_temp_c"]), 2),
        "air_temp_c": round(float(last["air_temp_c"]), 2),
        "air_humidity_pct": round(float(last["air_humidity_pct"]), 2),
        "irrigation_fraction": round(float(last_raw.get("irrigation_fraction", 0.0)), 2),
        "threshold_pct": threshold,
    }

    payload = {
        "meta": {
            "start": ts[0],
            "end": ts[-1],
            "step_min": 30,
            "n": len(ts),
            "threshold_pct": threshold,
        },
        "timestamps": ts,
        "moisture": moisture,
        "current": current,
        "forecast": {
            "origin_timestamp": latest["origin_timestamp"],
            "origin_moisture_pct": latest["origin_moisture_pct"],
            "timestamps": latest["timestamps"],
            "models": latest["models"],
        },
        "metrics": metrics,
    }

    html = TEMPLATE.replace("__DATA__", json.dumps(payload, ensure_ascii=False))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"[site] wrote {OUT}  ({OUT.stat().st_size} bytes)")
    print(f"[site] history {len(ts)} points ({ts[0]} .. {ts[-1]}), "
          f"current {current['moisture_pct']} %, "
          f"forecast {len(latest['timestamps'])} steps from {latest['origin_timestamp']}")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Soil Moisture — Past, Current, Forecast</title>
<style>
  :root{
    --bg:#F6F4EF; --ink:#1F2A24; --muted:#6A7A70; --line:#E3DED4;
    --green:#1E3A2B; --green2:#1E7A46; --amber:#B45309; --purple:#6D4AA8;
    --card:#FFFFFF;
  }
  *{box-sizing:border-box}
  body{margin:0;font-family:-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
       background:var(--bg);color:var(--ink);line-height:1.45}
  header{background:var(--green);color:#fff;padding:26px 0 22px}
  .wrap{max-width:1080px;margin:0 auto;padding:0 22px}
  h1{font-size:25px;margin:0 0 4px;font-weight:700;letter-spacing:.2px}
  header .sub{font-size:13px;opacity:.82}
  nav{margin-top:16px;display:flex;gap:8px;flex-wrap:wrap}
  nav a{color:#fff;text-decoration:none;font-size:13px;padding:5px 13px;
        border:1px solid rgba(255,255,255,.35);border-radius:999px}
  nav a:hover{background:rgba(255,255,255,.14)}
  main{padding:26px 0 10px}
  section{margin-bottom:34px}
  h2{font-size:19px;margin:0 0 3px;color:var(--green)}
  .lead{font-size:13px;color:var(--muted);margin:0 0 12px}
  .card{background:var(--card);border:1px solid var(--line);border-radius:14px;
        padding:16px 18px;box-shadow:0 1px 2px rgba(0,0,0,.04)}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px}
  .kpi .lbl{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
  .kpi .num{font-size:30px;font-weight:700;color:var(--green);line-height:1.15;margin-top:2px}
  .kpi .num small{font-size:14px;font-weight:600;color:var(--muted)}
  .kpi .note{font-size:12px;color:var(--muted);margin-top:2px}
  .chip{display:inline-block;padding:2px 10px;border-radius:999px;font-size:12px;margin-top:6px}
  .ok{background:#DDF0E2;color:#14532D}
  .warn{background:#FBE3D6;color:#9A3412}
  .bar{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:8px;flex-wrap:wrap}
  .btns{display:flex;gap:6px}
  .btn{font:inherit;font-size:12px;padding:4px 12px;border-radius:999px;border:1px solid #CFC8BC;
       background:#fff;color:var(--ink);cursor:pointer}
  .btn.active{background:var(--green);color:#fff;border-color:var(--green)}
  .chart{position:relative}
  .chart svg{width:100%;height:auto;display:block}
  .tooltip{position:absolute;pointer-events:none;background:#1F2A24;color:#fff;
           padding:5px 9px;border-radius:6px;font-size:12px;white-space:nowrap;
           opacity:0;transition:opacity .08s;transform:translate(-50%,-120%)}
  .legend{display:flex;flex-wrap:wrap;gap:14px;font-size:12px;color:var(--muted);margin-top:8px}
  .legend i{display:inline-block;width:18px;height:0;border-top:2.5px solid;vertical-align:middle;
            margin-right:6px}
  .axis-note{font-size:11px;color:var(--muted);margin-top:4px}
  footer{border-top:1px solid var(--line);padding:16px 0 34px;font-size:12px;color:var(--muted)}
  footer a{color:var(--green);font-weight:600}
  code{font-size:12px;background:#EFEBE3;padding:1px 5px;border-radius:4px}
</style>
</head>
<body>
<header>
  <div class="wrap">
    <h1>Soil Moisture — Past, Current, Forecast</h1>
    <div class="sub">Project Semester 3 · Raspberry Pi 5 + FC-28 sensing path · 30-minute series, 12-hour forecast</div>
    <nav>
      <a href="#past">Past</a>
      <a href="#current">Current state</a>
      <a href="#forecast">Next 12 hours</a>
    </nav>
  </div>
</header>

<main class="wrap">

  <section id="past">
    <h2>Past</h2>
    <p class="lead">Cleaned soil-moisture record (30-minute averages of the public dataset). The dashed line is the irrigation threshold of about 40 %: the pump fires when the reading drops below it, which produces the saw-tooth.</p>
    <div class="card">
      <div class="bar">
        <div class="btns" id="rangeBtns">
          <button class="btn active" data-days="0">All 97 days</button>
          <button class="btn" data-days="30">Last 30 days</button>
          <button class="btn" data-days="7">Last 7 days</button>
        </div>
        <div class="axis-note" id="pastInfo"></div>
      </div>
      <div class="chart" id="pastChart"><div class="tooltip" id="pastTip"></div></div>
      <div class="legend"><span><i style="border-color:#1F2A24"></i>Soil moisture (% VWC)</span>
        <span><i style="border-color:#B45309;border-top-style:dashed"></i>Irrigation threshold ≈ 40 %</span></div>
    </div>
  </section>

  <section id="current">
    <h2>Current state</h2>
    <p class="lead" id="currentLead"></p>
    <div class="grid" id="currentCards"></div>
  </section>

  <section id="forecast">
    <h2>Next 12 hours</h2>
    <p class="lead">Twelve-hour forecast issued from the last observation. Five models were compared in the report; AR(4) (bold green) was the most accurate on held-out data.</p>
    <div class="card">
      <div class="chart" id="forecastChart"><div class="tooltip" id="forecastTip"></div></div>
      <div class="legend" id="forecastLegend"></div>
      <div class="axis-note" id="forecastInfo"></div>
    </div>
  </section>

</main>

<footer>
  <div class="wrap">
    Data: Ahmad, Z. (2026), <em>IoT-based Smart Irrigation Dataset</em>, Mendeley Data V1,
    DOI 10.17632/8h6s8y3gz2.1, CC BY 4.0. The dataset is <strong>semi-synthetic</strong> (the notes sheet states that soil moisture and irrigation targets are simulated;
    environmental columns are based on real logs). Series resampled from 1-minute rows to 30-minute means.
    <br>Report: <a href="ProjectSemester3_Report.pdf">ProjectSemester3_Report.pdf</a> ·
    Code: <a href="https://github.com/tanzihao123/ProjectSem3_2026">github.com/tanzihao123/ProjectSem3_2026</a>
    <br>Self-contained page: no external library, no network request; works offline.
  </div>
</footer>

<script>
const D = __DATA__;
const NS = "http://www.w3.org/2000/svg";
function el(name, attrs, parent){
  const e = document.createElementNS(NS, name);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}
function ts(s){ return new Date(s.replace(" ", "T")); }
function fmt(tsStr){ return tsStr.slice(5, 16); }
function niceTicks(lo, hi, n){
  const span = hi - lo, raw = span / n, mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map(x => x * mag).find(x => span / x <= n) || raw;
  const out = []; for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(6));
  return { ticks: out, step };
}

/* ---------------- Past chart ---------------- */
const pastWrap = document.getElementById("pastChart");
const pastTip = document.getElementById("pastTip");
let pastSvg = null, rangeDays = 0;
function renderPast(){
  const W = 1000, H = 310, L = 48, R = 16, T = 14, B = 30;
  pastWrap.querySelectorAll("svg").forEach(s => s.remove());
  if (pastSvg) pastSvg = null;
  pastSvg = el("svg", {viewBox: `0 0 ${W} ${H}`, role: "img"});
  pastWrap.insertBefore(pastSvg, pastTip);
  const N = D.moisture.length;
  const startIdx = rangeDays > 0 ? Math.max(0, N - rangeDays * 48) : 0;
  const n = N - startIdx;
  const x = i => L + (W - L - R) * (i / (n - 1));
  const lo = 34, hi = 70;
  const y = v => T + (H - T - B) * (1 - (v - lo) / (hi - lo));

  // grid + y labels
  for (const v of [40, 50, 60, 70]){
    el("line", {x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: "#E9E4DA", "stroke-width": 1}, pastSvg);
    el("text", {x: L - 8, y: y(v) + 4, "text-anchor": "end"}, pastSvg).textContent = v;
  }
  // x ticks: ~6 dates
  const nt = 6;
  for (let k = 0; k < nt; k++){
    const idx = startIdx + Math.round((n - 1) * k / (nt - 1));
    el("line", {x1: x(idx - startIdx), x2: x(idx - startIdx), y1: H - B, y2: H - B + 4,
                stroke: "#BDB6A8"}, pastSvg);
    el("text", {x: x(idx - startIdx), y: H - 10, "text-anchor": k === 0 ? "start" : (k === nt - 1 ? "end" : "middle")},
       pastSvg).textContent = fmt(D.timestamps[idx]);
  }
  // threshold
  el("line", {x1: L, x2: W - R, y1: y(40), y2: y(40), stroke: "#B45309",
              "stroke-width": 1.5, "stroke-dasharray": "5 4"}, pastSvg);
  el("text", {x: W - R - 4, y: y(40) - 5, "text-anchor": "end", fill: "#B45309",
              "font-size": 11}, pastSvg).textContent = "irrigation threshold ≈ 40 %";

  // line
  let dstr = "";
  for (let i = 0; i < n; i++){
    const v = D.moisture[startIdx + i];
    dstr += (i ? "L" : "M") + x(i).toFixed(1) + "," + y(v).toFixed(1);
  }
  el("path", {d: dstr, fill: "none", stroke: "#1F2A24", "stroke-width": 1.15}, pastSvg);

  // hover
  const cursor = el("circle", {r: 4, fill: "#1E7A46", stroke: "#fff", "stroke-width": 1.5,
                               opacity: 0}, pastSvg);
  const overlay = el("rect", {x: L, y: T, width: W - L - R, height: H - T - B,
                              fill: "transparent"}, pastSvg);
  overlay.addEventListener("mousemove", ev => {
    const rect = pastSvg.getBoundingClientRect();
    const px = (ev.clientX - rect.left) / rect.width * W;
    let i = Math.round((px - L) / (W - L - R) * (n - 1));
    i = Math.max(0, Math.min(n - 1, i));
    const idx = startIdx + i;
    cursor.setAttribute("cx", x(i)); cursor.setAttribute("cy", y(D.moisture[idx]));
    cursor.setAttribute("opacity", 1);
    pastTip.style.opacity = 1;
    pastTip.textContent = D.timestamps[idx].slice(0, 16) + "  ·  " + D.moisture[idx].toFixed(2) + " % VWC";
    const wr = pastWrap.getBoundingClientRect();
    pastTip.style.left = (ev.clientX - wr.left) + "px";
    pastTip.style.top = (ev.clientY - wr.top) + "px";
  });
  overlay.addEventListener("mouseleave", () => {
    cursor.setAttribute("opacity", 0); pastTip.style.opacity = 0;
  });
  document.getElementById("pastInfo").textContent =
    fmt(D.timestamps[startIdx]) + " → " + fmt(D.timestamps[N - 1]) + "   (" + n + " points)";
}
document.querySelectorAll("#rangeBtns .btn").forEach(b => {
  b.addEventListener("click", () => {
    rangeDays = +b.dataset.days;
    document.querySelectorAll("#rangeBtns .btn").forEach(x => x.classList.remove("active"));
    b.classList.add("active");
    renderPast();
  });
});

/* ---------------- Current state ---------------- */
(function(){
  const c = D.current;
  const below = c.moisture_pct < c.threshold_pct;
  document.getElementById("currentLead").textContent =
    "Last sample: " + c.timestamp.slice(0, 16) + " (local time of the dataset).";
  document.getElementById("currentCards").innerHTML = `
    <div class="card kpi">
      <div class="lbl">Soil moisture</div>
      <div class="num">${c.moisture_pct.toFixed(1)} <small>% VWC</small></div>
      <span class="chip ${below ? "warn" : "ok"}">${below ? "below" : "above"} the ${c.threshold_pct} % irrigation threshold</span>
      <div class="note">${below ? "The pump would be expected to run." : "No irrigation needed."}</div>
    </div>
    <div class="card kpi">
      <div class="lbl">Soil temperature</div>
      <div class="num">${c.soil_temp_c.toFixed(1)} <small>°C</small></div>
      <div class="note">DS18B20 probe (dataset)</div>
    </div>
    <div class="card kpi">
      <div class="lbl">Air temperature</div>
      <div class="num">${c.air_temp_c.toFixed(1)} <small>°C</small></div>
      <div class="note">DHT11, next to the pot</div>
    </div>
    <div class="card kpi">
      <div class="lbl">Air humidity</div>
      <div class="num">${c.air_humidity_pct.toFixed(1)} <small>% RH</small></div>
      <div class="note">DHT11, next to the pot</div>
    </div>`;
})();

/* ---------------- Forecast chart ---------------- */
(function(){
  const wrap = document.getElementById("forecastChart");
  const tip = document.getElementById("forecastTip");
  const W = 1000, H = 330, L = 48, R = 18, T = 16, B = 32;
  const svg = el("svg", {viewBox: `0 0 ${W} ${H}`, role: "img"});
  wrap.insertBefore(svg, tip);

  const histN = 48;
  const N = D.moisture.length;
  const hist = D.moisture.slice(N - histN);
  const models = D.forecast.models;
  const names = Object.keys(models);

  const xs = -24, xe = 12;                      // hours relative to "now"
  const x = h => L + (W - L - R) * (h - xs) / (xe - xs);
  const allVals = hist.concat(...names.map(k => models[k]));
  let lo = Math.min(40, ...allVals) - 2, hi = Math.max(...allVals) + 2;
  const y = v => T + (H - T - B) * (1 - (v - lo) / (hi - lo));

  for (const v of niceTicks(lo, hi, 5).ticks){
    el("line", {x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: "#E9E4DA"}, svg);
    el("text", {x: L - 8, y: y(v) + 4, "text-anchor": "end"}, svg).textContent = v;
  }
  // x ticks by hour
  for (let h = xs; h <= xe; h += 6){
    el("line", {x1: x(h), x2: x(h), y1: H - B, y2: H - B + 4, stroke: "#BDB6A8"}, svg);
    el("text", {x: x(h), y: H - 10, "text-anchor": h === xs ? "start" : (h === xe ? "end" : "middle")}, svg).textContent =
      (h === 0 ? "now" : (h > 0 ? "+" + h + " h" : h + " h"));
  }
  // now line
  el("line", {x1: x(0), x2: x(0), y1: T, y2: H - B, stroke: "#9AA39D",
              "stroke-width": 1, "stroke-dasharray": "2 3"}, svg);
  // threshold
  if (lo < 40 && hi > 40){
    el("line", {x1: L, x2: W - R, y1: y(40), y2: y(40), stroke: "#B45309",
                "stroke-width": 1.4, "stroke-dasharray": "5 4"}, svg);
    el("text", {x: W - R - 4, y: y(40) - 5, "text-anchor": "end", fill: "#B45309"}, svg)
      .textContent = "threshold ≈ 40 %";
  }

  // history
  let dh = "";
  for (let i = 0; i < histN; i++){
    const h = (i - (histN - 1)) * 0.5;
    dh += (i ? "L" : "M") + x(h).toFixed(1) + "," + y(hist[i]).toFixed(1);
  }
  el("path", {d: dh, fill: "none", stroke: "#1F2A24", "stroke-width": 1.6}, svg);

  const style = {
    "Linear AR(4)": {color: "#1E7A46", width: 2.8, dash: ""},
    "Linear trend": {color: "#B45309", width: 1.3, dash: "2 3"},
    "Persistence": {color: "#9AA39D", width: 1.3, dash: "5 4"},
    "LSTM (24)": {color: "#6D4AA8", width: 1.2, dash: ""},
    "LSTM ensemble": {color: "#6D4AA8", width: 1.6, dash: "6 3"}
  };
  const order = ["Linear AR(4)", "Persistence", "LSTM ensemble", "LSTM (24)", "Linear trend"]
    .filter(k => models[k]);
  for (const k of order){
    const st = style[k] || {color: "#555", width: 1.3, dash: ""};
    const vals = models[k];
    let d = "M" + x(0).toFixed(1) + "," + y(hist[histN - 1]).toFixed(1);
    vals.forEach((v, i) => {
      const h = (i + 1) * 0.5;
      d += "L" + x(h).toFixed(1) + "," + y(v).toFixed(1);
    });
    const attrs = {d: d, fill: "none", stroke: st.color, "stroke-width": st.width};
    if (st.dash) attrs["stroke-dasharray"] = st.dash;
    el("path", attrs, svg);
  }
  // hover: nearest lead-hour, list values
  const cursor = el("line", {y1: T, y2: H - B, stroke: "#1F2A24", "stroke-width": 1,
                             opacity: 0}, svg);
  const overlay = el("rect", {x: L, y: T, width: W - L - R, height: H - T - B,
                              fill: "transparent"}, svg);
  overlay.addEventListener("mousemove", ev => {
    const rect = svg.getBoundingClientRect();
    const px = (ev.clientX - rect.left) / rect.width * W;
    const h = Math.round(((px - L) / (W - L - R) * (xe - xs) + xs) * 2) / 2;
    if (h <= 0 || h > 12){ tip.style.opacity = 0; cursor.setAttribute("opacity", 0); return; }
    const i = Math.round(h * 2) - 1;
    cursor.setAttribute("x1", x(h)); cursor.setAttribute("x2", x(h)); cursor.setAttribute("opacity", 0.35);
    let txt = "+" + h + " h (" + D.forecast.timestamps[i].slice(11, 16) + ")";
    for (const k of order) txt += "\n" + k + ": " + models[k][i].toFixed(2) + " %";
    tip.style.whiteSpace = "pre"; tip.textContent = txt; tip.style.opacity = 1;
    const wr = wrap.getBoundingClientRect();
    tip.style.left = (ev.clientX - wr.left) + "px";
    tip.style.top = (ev.clientY - wr.top) + "px";
  });
  overlay.addEventListener("mouseleave", () => { tip.style.opacity = 0; cursor.setAttribute("opacity", 0); });

  // legend
  const leg = document.getElementById("forecastLegend");
  leg.innerHTML = '<span><i style="border-color:#1F2A24"></i>observed (last 24 h)</span>' +
    '<span><i style="border-color:#B45309;border-top-style:dashed"></i>threshold ≈ 40 %</span>' +
    order.map(k => {
      const st = style[k] || {color: "#555", dash: ""};
      const ls = st.dash ? (st.dash === "2 3" ? "dotted" : "dashed") : "solid";
      return '<span><i style="border-color:' + st.color + ';border-top-style:' + ls + '"></i>' + k + '</span>';
    }).join("");
  const m = D.metrics;
  document.getElementById("forecastInfo").textContent =
    "Forecast issued " + D.forecast.origin_timestamp + " from " +
    D.forecast.origin_moisture_pct.toFixed(2) + " % VWC, 24 steps × 30 min. " +
    "Held-out 12 h accuracy: AR(4) RMSE " + m["Linear AR(4)"].rmse_pct.toFixed(2) +
    " %, LSTM ensemble " + m["LSTM ensemble"].rmse_pct.toFixed(2) +
    " %, persistence " + m["Persistence"].rmse_pct.toFixed(2) +
    " %, trend " + m["Linear trend"].rmse_pct.toFixed(2) + " %.";
})();

renderPast();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
