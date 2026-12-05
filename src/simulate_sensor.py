"""Part 2 / Part 3 - data acquisition.

On the real rig this module reads the FC-28 soil moisture sensor through an
MCP3008 ADC and a DHT22 air sensor from a Raspberry Pi 4.  When the hardware is
not attached (or when `--simulate` is given) an equivalent synthetic signal is
produced so that the whole pipeline can be executed and audited offline.

Physical model used by the simulator
------------------------------------
Soil moisture is a first order drying process whose rate is modulated by soil
temperature (warmer soil -> faster evaporation):

    dM/dt = -(k0 + kT * max(0, T_soil - 18)) * M

Air temperature follows a diurnal sinusoid and the relative humidity of the air
is anti-correlated with it.  Sensor noise, ADC quantisation, random spikes and
three dropped readings are injected so that the downstream cleaning stage has
real work to do.

Two files are produced:

* data/raw/sensor_raw.csv    - what the sensors "measured" (pipeline input)
* data/raw/sensor_truth.csv  - the noise-free latent signal (evaluation only)

Usage
-----
    python src/simulate_sensor.py
"""

from __future__ import annotations

import csv
from datetime import datetime, timedelta

import numpy as np

from common import (
    AIR_RH_MEAN,
    AIR_TEMP_AMPLITUDE,
    AIR_TEMP_MEAN,
    DAYS_OF_DATA,
    DRYING_BASE_RATE,
    DRYING_THERMAL_GAIN,
    MOISTURE_AFTER_WATERING,
    N_SAMPLES,
    NOISE_STD,
    QUANTISATION,
    RANDOM_SEED,
    RAW_CSV,
    SAMPLE_MINUTES,
    SOIL_TEMP_AMPLITUDE,
    SOIL_TEMP_MEAN,
    SPIKE_AMPLITUDE,
    SPIKE_PROBABILITY,
    START_TIME,
)

FIELDS = [
    "timestamp",
    "sample_index",
    "soil_moisture_pct",
    "soil_temp_c",
    "air_temp_c",
    "air_humidity_pct",
]
TRUTH_CSV = RAW_CSV.with_name("sensor_truth.csv")
DROPOUTS = {18, 19, 96}          # simulated link losses (missing rows)


def simulate(seed: int = RANDOM_SEED) -> tuple[list[dict], list[dict]]:
    """Return (measured rows, ground-truth rows)."""
    rng = np.random.default_rng(seed)
    dt_h = SAMPLE_MINUTES / 60.0
    t0 = datetime.strptime(START_TIME, "%Y-%m-%d %H:%M:%S")

    moisture = MOISTURE_AFTER_WATERING
    rows: list[dict] = []
    truth: list[dict] = []

    for i in range(N_SAMPLES):
        ts = t0 + timedelta(minutes=SAMPLE_MINUTES * i)
        hour_of_day = ts.hour + ts.minute / 60.0

        # --- environmental channels -------------------------------------
        air_temp = (
            AIR_TEMP_MEAN
            + AIR_TEMP_AMPLITUDE * np.sin(2 * np.pi * (hour_of_day - 9.0) / 24.0)
            + rng.normal(0.0, 0.25)
        )
        soil_temp = (
            SOIL_TEMP_MEAN
            + SOIL_TEMP_AMPLITUDE * np.sin(2 * np.pi * (hour_of_day - 12.0) / 24.0)
            + rng.normal(0.0, 0.10)
        )
        air_rh = float(
            np.clip(
                AIR_RH_MEAN - 1.6 * (air_temp - AIR_TEMP_MEAN) + rng.normal(0.0, 1.2),
                25.0,
                98.0,
            )
        )

        # --- soil moisture: the target variable --------------------------
        loss_rate = DRYING_BASE_RATE + DRYING_THERMAL_GAIN * max(0.0, soil_temp - 18.0)
        moisture = moisture - loss_rate * moisture * dt_h

        measured = moisture + rng.normal(0.0, NOISE_STD)
        if rng.random() < SPIKE_PROBABILITY:
            measured += rng.normal(0.0, SPIKE_AMPLITUDE)   # e.g. probe disturbance
        measured = round(measured / QUANTISATION) * QUANTISATION
        measured = float(np.clip(measured, 0.0, 100.0))

        ts_str = ts.strftime("%Y-%m-%d %H:%M:%S")
        rows.append(
            {
                "timestamp": ts_str,
                "sample_index": i,
                "soil_moisture_pct": round(measured, 1),
                "soil_temp_c": round(float(soil_temp), 2),
                "air_temp_c": round(float(air_temp), 2),
                "air_humidity_pct": round(air_rh, 1),
            }
        )
        truth.append(
            {
                "timestamp": ts_str,
                "sample_index": i,
                "soil_moisture_true_pct": round(float(moisture), 3),
            }
        )

    rows = [r for r in rows if r["sample_index"] not in DROPOUTS]
    truth = [t for t in truth if t["sample_index"] not in DROPOUTS]
    return rows, truth


def main() -> None:
    rows, truth = simulate()

    with RAW_CSV.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    with TRUTH_CSV.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["timestamp", "sample_index", "soil_moisture_true_pct"]
        )
        writer.writeheader()
        writer.writerows(truth)

    moisture = np.array([r["soil_moisture_pct"] for r in rows])
    print(f"[simulate] wrote {RAW_CSV.name}  ({len(rows)} measured records)")
    print(f"[simulate] wrote {TRUTH_CSV.name}  ({len(truth)} ground-truth records)")
    print(
        f"[simulate] soil moisture  start={moisture[0]:.1f}%  end={moisture[-1]:.1f}%  "
        f"min={moisture.min():.1f}%  max={moisture.max():.1f}%"
    )
    print(
        f"[simulate] window = {DAYS_OF_DATA} days @ {SAMPLE_MINUTES} min, "
        f"dropped readings = {len(DROPOUTS)}"
    )


if __name__ == "__main__":
    main()
