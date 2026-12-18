# Project Semester 3 — Using Agile with Raspberry Pi and Sensors for Humidity Trend Modelling and Prediction

An end-to-end demonstrator: a Raspberry Pi + FC-28 soil-moisture acquisition path
(specified and coded, no probe available), a 30-minute soil-moisture series imported from a
public semi-synthetic dataset, five forecasters (persistence, linear trend, AR(4), LSTM,
LSTM ensemble) producing **12-hour forecasts**, and the comparison of their accuracy. The
work was planned and executed inside a single two-week Scrum Sprint.

**No soil-moisture probe was available for this run.** The wiring, the calibration and the
`spidev` read loop are specified and coded (§3 below). The measurements come from a public
dataset instead: the *IoT-based Smart Irrigation Dataset* (Mendeley Data, DOI
10.17632/8h6s8y3gz2.1, CC BY 4.0), imported by `src/import_external.py` and documented in
`data/external/PROVENANCE.md`. Its own notes sheet calls it **semi-synthetic**: the
environmental columns are based on real logs, the soil moisture and irrigation targets are
simulated, and noise / missing cells / outliers were injected on purpose. This is stated
again in §3.1, §3.4 and §4.2 of the report.

Everything runs with **numpy + matplotlib only** — no deep-learning framework is required.
The LSTM is implemented from scratch (forward pass, analytic back-propagation through
time, Adam) so that the same code can run on the Raspberry Pi itself.

---

## 1. Repository layout

```
ProjectSem3/
├── agile/
│   ├── sprint_data.py                 # single source of truth for all Agile artefacts
│   └── Scrum_Sprint1_Burndown.xlsx    # product backlog, sprint backlog, burndown chart
├── data/
│   ├── external/                      # original dataset, provenance, derivation steps
│   ├── raw/                           # sensor_raw.csv (30-min resampled input)
│   └── processed/                     # cleaned and normalised series
├── docs/
│   ├── ProjectSemester3_Report.docx   # technical report (source)
│   └── ProjectSemester3_Report.pdf    # submission copy
├── figures/                           # every figure used in the report
├── out/                               # JSON metrics produced by the pipeline
├── src/
│   ├── common.py                      # paths and acquisition constants
│   ├── import_external.py             # 1-min public dataset -> 30-min project schema
│   ├── preprocess.py                  # gap filling, denoising, normalisation
│   ├── analyze.py                     # descriptive statistics and figures
│   ├── models.py                      # persistence, trend, AR(4), LSTM
│   ├── evaluate.py                    # rolling-origin 12-hour forecasts + metrics
│   ├── plot_burndown.py               # Sprint burndown figure
│   ├── plot_diagrams.py               # architecture and wiring figures
│   └── run_pipeline.py                # run everything in order
├── tools/
│   ├── build_agile_xlsx.py            # Excel Scrum workbook
│   ├── build_report.py                # technical report builder
│   ├── report_lib.py                  # docx styling helpers
│   └── tune_lstm.py                   # LSTM hyper-parameter search (validation only)
└── video/
    └── demo_script.md                 # script / storyboard of the < 10 min demo
```

## 2. Reproducing the results

```bash
# matplotlib + numpy (Python 3.10+)
python -m pip install -r requirements.txt

# full pipeline: acquire -> clean -> analyse -> model -> evaluate -> figures
python src/run_pipeline.py
```

The Excel workbook and the report are built with the python-docx / openpyxl stack:

```bash
python tools/build_agile_xlsx.py
python tools/build_report.py
```

### Filling in the cover page

The six cover fields (name, NUIST ID, SETU ID, e-mail, GitHub URL, video URL) are read from
`out/report_meta.json`. Create it and rebuild the report:

```json
{
  "name": "Your Name",
  "nuist_id": "2023xxxxxx",
  "setu_id": "20xxxxxx",
  "email": "you@example.com",
  "github": "https://github.com/<user>/ProjectSem3_2026",
  "video": "https://www.bilibili.com/video/BVxxxxxxxx"
}
```

If the file is absent the fields are rendered as blank rules, ready to be filled by hand.

### Rebuilding the report with a correct table of contents

The contents page needs the real page numbers, which only exist after a first render:

```bash
python tools/build_report.py                     # 1. DOCX with placeholder numbers
# 2. convert DOCX -> PDF (LibreOffice / Word "Save as PDF")
python tools/make_toc_pages.py docs/ProjectSemester3_Report.pdf   # 3. locate headings
python tools/build_report.py                     # 4. DOCX with real page numbers
# 5. convert again; the pagination is stable because only the numbers changed
```

## 3. Running it on real hardware

`src/import_external.py` turns the public 1-minute dataset into the project schema. To use a
physical rig instead, replace that import step with the MCP3008 read below — the CSV schema
stays identical, so nothing downstream changes. The 620 / 310 calibration pair is the usual
value for this module; re-measure it on the actual soil and probe spacing before trusting
the percentages:

```python
import spidev, time, csv
from datetime import datetime

spi = spidev.SpiDev()
spi.open(0, 0)                      # bus 0, CE0
spi.max_speed_hz = 1_350_000

def read_adc(channel: int) -> int:
    r = spi.xfer2([1, (8 + channel) << 4, 0])
    return ((r[1] & 3) << 8) | r[2]         # 0..1023

while True:
    raw = read_adc(0)                       # FC-28 analogue output on CH0
    moisture = 100.0 * (620 - raw) / (620 - 310)   # calibrated: 620 dry, 310 wet
    with open("data/raw/sensor_raw.csv", "a", newline="") as fh:
        csv.writer(fh).writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                 "", round(moisture, 1), "", "", ""])
    time.sleep(1800)
```

## 4. Headline results (12-hour rolling forecasts, % VWC)

| Model | RMSE | MAE | MAPE | R² |
|---|---|---|---|---|
| Persistence | 4.193 | 3.280 | 6.87 % | −0.269 |
| Linear regression (time trend) | 10.922 | 8.511 | 17.78 % | −7.612 |
| Linear regression AR(4) | **2.947** | **2.160** | **4.56 %** | **0.373** |
| LSTM (24) | 4.235 | 2.867 | 6.07 % | −0.295 |
| LSTM (3-seed ensemble) | 4.606 | 2.879 | 6.18 % | −0.532 |

On the 97-day record the moisture is a saw-tooth driven by an automatic irrigation pump.
The short-lag AR(4) model is the best forecaster; a linear trend, best on a smooth decay,
fails badly because it extrapolates a slope across irrigation resets it cannot see. The
report discusses the mechanism in Section 4.8.

## 5. Agile artefacts

* `agile/Scrum_Sprint1_Burndown.xlsx` — product backlog (9 user stories, 40 story points,
  60 h), sprint backlog (24 tasks), burndown table with live Excel formulas and a chart.
* `figures/fig5_burndown.png` — the same burndown chart as used in the report.
* All Agile numbers are defined once in `agile/sprint_data.py`; the workbook, the figure
  and the report are all generated from it, so they cannot drift apart.

## 5.1 Web console (no command line)

`docs/index.html` is a self-contained page (inline CSS, JS and data; no external
request) with three sections: **Past** (cleaned 30-minute record, 97 days, with
range buttons and a hover readout), **Current state** (last observation and the
40 % irrigation-threshold status) and **Next 12 hours** (forecasts from the last
observation for the five models). Regenerate it with:

```bash
python tools/build_site.py
```

Open the file by double-clicking, or enable GitHub Pages
(Settings -> Pages -> branch `main`, folder `/docs`) and share
`https://tanzihao123.github.io/ProjectSem3_2026/`.

## 5.2 Presentation deck

`docs/ProjectSemester3_Presentation.pptx` (13 slides, 16:9, editable shapes + images,
speaker notes on every slide) and its PDF. Rebuild with:

```bash
python tools/build_deck.py
```

## 6. Licence / attribution

Coursework for *Project Semester 3* (NUIST / SETU). The measurements in `data/raw` are
resampled from the public dataset described in `data/external/PROVENANCE.md`
(Ahmad, Z. 2026, DOI 10.17632/8h6s8y3gz2.1, CC BY 4.0; changes are listed there). Once a
probe is in hand, replace the import step with the MCP3008 read in §3 and re-run.
