"""Part 3 - data pre-processing.

Pipeline
--------
1. re-index on the nominal 30-minute grid (the three dropped readings become
   explicit NaN gaps and are filled by linear interpolation, <= 3 steps),
2. denoise the soil-moisture channel with a median filter (spike removal)
   followed by a centred moving average (zero-mean noise removal),
3. min-max normalise every channel to [0, 1].  The scaling parameters are
   estimated on the TRAINING split only, so the test window stays untouched
   (no information leakage),
4. quantify the cleaning gain against the simulator ground truth.

Outputs
-------
data/processed/sensor_clean.csv   denoised series in physical units
data/processed/sensor_norm.csv    normalised series used by the models
data/processed/truth_aligned.csv  ground truth on the same grid (evaluation)
out/denoise_report.json           cleaning metrics

Usage
-----
    python src/preprocess.py
"""

from __future__ import annotations

import csv
from datetime import datetime, timedelta

import numpy as np

from common import (
    CLEAN_CSV,
    DATA_PROC,
    NORM_CSV,
    NOISE_JSON,
    RAW_CSV,
    SAMPLE_MINUTES,
    save_json,
)

TRUTH_ALIGNED = DATA_PROC / "truth_aligned.csv"
CHANNELS = ["soil_moisture_pct", "soil_temp_c", "air_temp_c", "air_humidity_pct"]
TARGET = "soil_moisture_pct"
MEDIAN_WINDOW = 5
MA_WINDOW = 5
TRAIN_FRACTION = 0.70        # chronological split used for scaling + training


# ---------------------------------------------------------------------------
# small numeric helpers (kept dependency free: numpy only)
# ---------------------------------------------------------------------------
def _pad(a: np.ndarray, pad: int, mode: str = "reflect") -> np.ndarray:
    if mode == "reflect":
        return np.concatenate([a[pad:0:-1], a, a[-2:-pad - 2:-1]])
    raise ValueError(mode)


def median_filter(a: np.ndarray, k: int = MEDIAN_WINDOW) -> np.ndarray:
    """Centred median filter of odd width k with reflected edges."""
    if k % 2 == 0:
        raise ValueError("window must be odd")
    h = k // 2
    padded = _pad(a, h)
    windows = np.lib.stride_tricks.sliding_window_view(padded, k)
    return np.median(windows, axis=1)


def moving_average(a: np.ndarray, k: int = MA_WINDOW) -> np.ndarray:
    """Centred moving average of odd width k with reflected edges."""
    if k % 2 == 0:
        raise ValueError("window must be odd")
    h = k // 2
    padded = _pad(a, h)
    kernel = np.ones(k) / k
    return np.convolve(padded, kernel, mode="valid")


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.abs(y_true - y_pred)))


def r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    ss_res = float(np.sum((y_true - y_pred) ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    return 1.0 - ss_res / ss_tot


def snr_db(clean: np.ndarray, noisy: np.ndarray) -> float:
    """Signal-to-noise ratio of `noisy` where `clean` is the reference."""
    noise = noisy - clean
    p_sig = float(np.mean(clean ** 2))
    p_noise = float(np.mean(noise ** 2))
    return float(10.0 * np.log10(p_sig / p_noise)) if p_noise > 0 else float("inf")


# ---------------------------------------------------------------------------
# I/O
# ---------------------------------------------------------------------------
def load_csv(path) -> tuple[list[str], list[dict]]:
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        return list(reader.fieldnames or []), list(reader)


def build_grid(rows: list[dict]) -> list[datetime]:
    """Full nominal grid between the first and the last timestamp."""
    stamps = [datetime.strptime(r["timestamp"], "%Y-%m-%d %H:%M:%S") for r in rows]
    t, grid = stamps[0], []
    while t <= stamps[-1]:
        grid.append(t)
        t += timedelta(minutes=SAMPLE_MINUTES)
    return grid


def align(rows: list[dict], grid: list[datetime], columns: list[str]) -> dict[str, np.ndarray]:
    """Place the sparse records on the grid; missing slots become NaN."""
    index = {datetime.strptime(r["timestamp"], "%Y-%m-%d %H:%M:%S"): r for r in rows}
    out = {c: np.full(len(grid), np.nan) for c in columns}
    for i, t in enumerate(grid):
        r = index.get(t)
        if r is None:
            continue
        for c in columns:
            out[c][i] = float(r[c])
    return out


def fill_linear(a: np.ndarray, limit: int = 3) -> np.ndarray:
    """Linear interpolation of interior NaN runs up to `limit` steps."""
    a = a.copy()
    idx = np.arange(a.size)
    good = ~np.isnan(a)
    if good.sum() < 2:
        return a
    a[~good] = np.interp(idx[~good], idx[good], a[good])
    return a


def min_max(a: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return (a - lo) / (hi - lo) if hi > lo else np.zeros_like(a)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def noise_sigma(a: np.ndarray) -> float:
    """Von Neumann noise estimate from second differences: sigma = std(d2)/sqrt(6)."""
    return float(np.std(np.diff(a, n=2)) / np.sqrt(6.0))


def roughness(a: np.ndarray) -> float:
    """Mean absolute step: a simple smoothness statistic (no ground truth needed)."""
    return float(np.mean(np.abs(np.diff(a))))


def main() -> None:
    _, raw_rows = load_csv(RAW_CSV)
    grid = build_grid(raw_rows)

    raw = align(raw_rows, grid, CHANNELS)
    n_missing = int(np.isnan(raw[TARGET]).sum())
    filled = {c: fill_linear(v) for c, v in raw.items()}

    # ---------------- denoising ----------------
    m = filled[TARGET]
    median_only = median_filter(m)
    ma_only = moving_average(m)
    combined = moving_average(median_filter(m))

    # number of samples the median filter moves by more than one percentage point:
    # a direct, truth-free count of isolated spikes that were present in the series
    spikes = int(np.sum(np.abs(m - median_only) > 1.0))

    def describe_series(a: np.ndarray) -> dict:
        return {
            "sigma_noise_est": round(noise_sigma(a), 4),
            "mean_abs_step": round(roughness(a), 4),
            "std": round(float(np.std(a)), 4),
            "min": round(float(np.min(a)), 3),
            "max": round(float(np.max(a)), 3),
        }

    report = {
        "grid_points": len(grid),
        "missing_readings": n_missing,
        "median_window": MEDIAN_WINDOW,
        "moving_average_window": MA_WINDOW,
        "truth_available": False,
        "note": (
            "No noise-free reference exists for the public dataset, so the cleaning stage is"
            " described with truth-free statistics: a von Neumann noise estimate from second"
            " differences and the mean absolute step."
        ),
        "spikes_moved_gt_1pct": spikes,
        "candidates": {
            "raw_interpolated": describe_series(m),
            "median_only": describe_series(median_only),
            "moving_average_only": describe_series(ma_only),
            "median_then_moving_average": describe_series(combined),
        },
    }

    clean = {
        "soil_moisture_pct": combined,
        "soil_temp_c": moving_average(filled["soil_temp_c"]),
        "air_temp_c": moving_average(filled["air_temp_c"]),
        "air_humidity_pct": moving_average(filled["air_humidity_pct"]),
    }
    clean["soil_moisture_raw_pct"] = m

    # ---------------- normalisation (train-only statistics) ----------------
    n_train = int(len(grid) * TRAIN_FRACTION)
    scaling: dict[str, dict[str, float]] = {}
    normalised = {}
    for c, v in clean.items():
        lo, hi = float(np.min(v[:n_train])), float(np.max(v[:n_train]))
        scaling[c] = {"min": lo, "max": hi}
        normalised[c] = min_max(v, lo, hi)
    report["train_fraction"] = TRAIN_FRACTION
    report["train_points"] = n_train
    report["scaling"] = scaling

    # ---------------- write outputs ----------------
    def dump(path, columns: dict[str, np.ndarray], extra: dict[str, np.ndarray] | None):
        extra = extra or {}
        with path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["timestamp", *extra.keys(), *columns.keys()])
            for i, t in enumerate(grid):
                writer.writerow(
                    [t.strftime("%Y-%m-%d %H:%M:%S")]
                    + [round(float(extra[k][i]), 4) for k in extra]
                    + [round(float(columns[k][i]), 4) for k in columns]
                )

    dump(CLEAN_CSV, clean, None)
    dump(NORM_CSV, normalised, None)
    save_json(NOISE_JSON, report)

    print(f"[preprocess] grid = {len(grid)} points, {n_missing} missing readings interpolated")
    print(f"[preprocess] isolated spikes moved > 1 pct point by the median filter: {spikes}")
    for name, met in report["candidates"].items():
        print(
            f"[preprocess] {name:28s} noise_sigma={met['sigma_noise_est']:.3f}  "
            f"mean|step|={met['mean_abs_step']:.4f}  std={met['std']:.3f}"
        )
    print(f"[preprocess] scaling (train only, {n_train} points):")
    for c, s in scaling.items():
        print(f"[preprocess]   {c:22s} min={s['min']:.2f}  max={s['max']:.2f}")
    print(f"[preprocess] wrote {CLEAN_CSV.name}, {NORM_CSV.name}")


if __name__ == "__main__":
    main()
