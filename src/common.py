"""Shared configuration for the ProjectSem3 pipeline.

Project : Using Agile with Raspberry Pi and Sensors for
          Humidity Trend Modeling and Prediction
Module  : common.py  -- paths, constants, small helpers
"""

from __future__ import annotations

import json
import pathlib

# ----------------------------------------------------------------------------
# Project layout
# ----------------------------------------------------------------------------
ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROC = ROOT / "data" / "processed"
FIGURES = ROOT / "figures"
OUT = ROOT / "out"

for _d in (DATA_RAW, DATA_PROC, FIGURES, OUT):
    _d.mkdir(parents=True, exist_ok=True)

RAW_CSV = DATA_RAW / "sensor_raw.csv"
CLEAN_CSV = DATA_PROC / "sensor_clean.csv"
NORM_CSV = DATA_PROC / "sensor_norm.csv"
NOISE_JSON = OUT / "denoise_report.json"
STATS_JSON = OUT / "descriptive_stats.json"
METRICS_JSON = OUT / "model_metrics.json"

# ----------------------------------------------------------------------------
# Acquisition settings (identical on the real rig and in simulation)
# ----------------------------------------------------------------------------
SAMPLE_MINUTES = 30          # sampling period
SAMPLES_PER_DAY = 24 * 60 // SAMPLE_MINUTES   # 48
DAYS_OF_DATA = 3             # >= 2 days required by the assignment
N_SAMPLES = DAYS_OF_DATA * SAMPLES_PER_DAY + 1  # inclusive end point -> 145

START_TIME = "2026-03-06 08:00:00"   # inside Sprint 2 window

RANDOM_SEED = 42

# Sensor / physics parameters of the simulator
MOISTURE_AFTER_WATERING = 62.0   # % VWC right after the pot is watered
DRYING_BASE_RATE = 0.0085        # 1/h, moisture-independent loss
DRYING_THERMAL_GAIN = 0.00042    # extra 1/h per degC of soil temperature
SOIL_TEMP_MEAN = 21.5
SOIL_TEMP_AMPLITUDE = 2.6
AIR_TEMP_MEAN = 22.0
AIR_TEMP_AMPLITUDE = 5.5
AIR_RH_MEAN = 68.0
NOISE_STD = 0.9                  # % VWC, white sensor noise
SPIKE_PROBABILITY = 0.02
SPIKE_AMPLITUDE = 4.0
QUANTISATION = 0.1               # ADC resolution expressed in % VWC


def fig(name: str) -> pathlib.Path:
    """Absolute path of a figure inside figures/."""
    return FIGURES / name


def save_json(path: pathlib.Path, payload) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def load_json(path: pathlib.Path):
    return json.loads(path.read_text(encoding="utf-8"))
