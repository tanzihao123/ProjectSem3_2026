"""Import the public Mendeley dataset into the project schema.

Source
------
Ahmad, Zameer (2026). "IoT-based Smart Irrigation Dataset", Mendeley Data, V1.
DOI 10.17632/8h6s8y3gz2.1, license CC BY 4.0.
Semi-synthetic (stated in the dataset's own Notes sheet): the environmental
columns come from real logs, soil moisture and the irrigation targets are
simulated, and sensor noise / missing values / outliers / label errors were
injected on purpose.

Transformation performed here (documented in data/external/PROVENANCE.md)
-----------------------------------------------------------------------
* one pot is used (Keladi): Soil Moisture 1 / Soil Temp1 / Env Temp / Humidity
* single-minute values are validated and outliers are dropped (not clipped):
    moisture outside 10..90 %, soil temperature outside -10..60 C,
    air temperature outside 1..50 C, humidity outside 5..100 %
* the 1-minute stream is resampled to the 30-minute grid of the assignment
  (mean of the valid minutes in the bin; 8-30 valid minutes required)
* output columns follow data/raw/sensor_raw.csv
"""

from __future__ import annotations

import csv
import pathlib
from collections import defaultdict
from datetime import datetime

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "external" / "irrigation_continuous_v6.csv"
DST = ROOT / "data" / "raw" / "sensor_raw.csv"
BIN_MIN = 30
MIN_VALID_IN_BIN = 8

FIELDS = [
    "timestamp",
    "sample_index",
    "soil_moisture_pct",
    "soil_temp_c",
    "air_temp_c",
    "air_humidity_pct",
    "irrigation_fraction",
]


def valid(v, lo, hi):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    if x != x or x < lo or x > hi:
        return None
    return x


def main() -> None:
    with SRC.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))

    bins: dict[datetime, dict[str, list[float]]] = defaultdict(
        lambda: {"moist": [], "stemp": [], "atemp": [], "ahum": [], "irr": []}
    )
    n_used = 0
    for r in rows:
        ts = datetime.strptime(r["Timestamp"], "%Y-%m-%d %H:%M:%S")
        key = ts.replace(minute=0 if ts.minute < BIN_MIN else BIN_MIN, second=0, microsecond=0)
        m = valid(r["Soil Moisture 1"], 10, 90)
        st = valid(r["Soil Temp1"], -10, 60)
        at = valid(r["Env Temp"], 1, 50)
        ah = valid(r["Humidity"], 5, 100)
        if m is None or st is None or at is None or ah is None:
            continue
        b = bins[key]
        b["moist"].append(m)
        b["stemp"].append(st)
        b["atemp"].append(at)
        b["ahum"].append(ah)
        try:
            b["irr"].append(float(r["Keladi"]))
        except (TypeError, ValueError):
            b["irr"].append(0.0)
        n_used += 1

    keys = sorted(bins)
    out = []
    for k in keys:
        b = bins[k]
        if len(b["moist"]) < MIN_VALID_IN_BIN:
            continue
        out.append(
            (
                k.strftime("%Y-%m-%d %H:%M:%S"),
                len(out),
                round(float(np.mean(b["moist"])), 2),
                round(float(np.mean(b["stemp"])), 2),
                round(float(np.mean(b["atemp"])), 2),
                round(float(np.mean(b["ahum"])), 2),
                round(float(np.mean(b["irr"])), 3),
            )
        )

    with DST.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(FIELDS)
        w.writerows(out)

    moist = np.array([o[2] for o in out])
    print(f"[import] source minutes used: {n_used} of {len(rows)}")
    print(f"[import] 30-min bins written: {len(out)}  "
          f"({out[0][0]} .. {out[-1][0]})")
    print(f"[import] moisture mean={moist.mean():.2f} min={moist.min():.2f} max={moist.max():.2f}")
    print(f"[import] wrote {DST}")


if __name__ == "__main__":
    main()
