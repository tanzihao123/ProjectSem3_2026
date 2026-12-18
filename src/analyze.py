"""Part 3 - descriptive statistics and time-series visualisation.

Produces
--------
out/descriptive_stats.json
figures/fig2_denoise.png        raw vs median+MA denoised
figures/fig3_timeseries.png     all four channels over the 3-day window
figures/fig4_distribution.png   histogram / box plot of soil moisture

Usage
-----
    python src/analyze.py
"""

from __future__ import annotations

import csv
from datetime import datetime

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from common import CLEAN_CSV, DATA_PROC, FIGURES, NOISE_JSON, SAMPLE_MINUTES, STATS_JSON, load_json, save_json

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "figure.dpi": 200,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
    }
)

C_RAW = "#9e9e9e"
C_CLEAN = "#1565c0"
C_TRUTH = "#2e7d32"
C_TEMP = "#ef6c00"


def load(path, columns):
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    ts = [datetime.strptime(r["timestamp"], "%Y-%m-%d %H:%M:%S") for r in rows]
    data = {c: np.array([float(r[c]) for r in rows]) for c in columns}
    return ts, data


def describe(a: np.ndarray) -> dict:
    return {
        "n": int(a.size),
        "mean": round(float(np.mean(a)), 3),
        "std": round(float(np.std(a, ddof=1)), 3),
        "min": round(float(np.min(a)), 3),
        "q1": round(float(np.percentile(a, 25)), 3),
        "median": round(float(np.median(a)), 3),
        "q3": round(float(np.percentile(a, 75)), 3),
        "max": round(float(np.max(a)), 3),
        "range": round(float(np.max(a) - np.min(a)), 3),
        "cv_pct": round(float(np.std(a, ddof=1) / np.mean(a) * 100), 2),
    }


def fig_denoise(ts, data):
    fig, ax = plt.subplots(figsize=(8.6, 3.5))
    ax.plot(ts, data["soil_moisture_raw_pct"], color=C_RAW, lw=0.9, alpha=0.85,
            label="Raw sensor readings")
    ax.plot(ts, data["soil_moisture_pct"], color=C_CLEAN, lw=1.8,
            label="Median (k=5) + moving average (k=5)")
    ax.set_xlabel("Date / time")
    ax.set_ylabel("Soil moisture (% VWC)")
    ax.set_title("Effect of denoising on the soil-moisture channel", fontweight="bold")
    ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=8))
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(ax.xaxis.get_major_locator()))
    ax.legend(loc="upper right", fontsize=8, framealpha=0.95)
    for lbl in ax.get_xticklabels():
        lbl.set_rotation(20)
        lbl.set_ha("right")
    fig.savefig(FIGURES / "fig2_denoise.png")
    plt.close(fig)


def fig_timeseries(ts, data):
    fig, axes = plt.subplots(3, 1, figsize=(8.6, 7.2), sharex=True)

    axes[0].plot(ts, data["soil_moisture_pct"], color=C_CLEAN, lw=1.8)
    axes[0].set_ylabel("Soil moisture\n(% VWC)")
    axes[0].set_title("Soil moisture and ambient conditions, 12 May - 16 August 2026",
                      fontweight="bold")

    axes[1].plot(ts, data["soil_temp_c"], color=C_TEMP, lw=1.5, label="Soil temperature")
    axes[1].plot(ts, data["air_temp_c"], color="#6a1b9a", lw=1.2, label="Air temperature")
    axes[1].set_ylabel("Temperature (°C)")
    axes[1].legend(loc="upper right", fontsize=8)

    axes[2].plot(ts, data["air_humidity_pct"], color="#00838f", lw=1.5)
    axes[2].set_ylabel("Air humidity\n(% RH)")
    axes[2].set_xlabel("Date / time")

    for ax in axes:
        ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=8))
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(ax.xaxis.get_major_locator()))
    for lbl in axes[-1].get_xticklabels():
        lbl.set_rotation(20)
        lbl.set_ha("right")
    fig.savefig(FIGURES / "fig3_timeseries.png")
    plt.close(fig)


def fig_distribution(a):
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(8.6, 3.2), gridspec_kw={"width_ratios": [3, 1]}
    )
    ax1.hist(a, bins=18, color=C_CLEAN, edgecolor="white", alpha=0.9)
    ax1.axvline(float(np.mean(a)), color="#c62828", ls="--", lw=1.4,
                label=f"mean = {np.mean(a):.2f}%")
    ax1.axvline(float(np.median(a)), color="#2e7d32", ls=":", lw=1.6,
                label=f"median = {np.median(a):.2f}%")
    ax1.set_xlabel("Soil moisture (% VWC)")
    ax1.set_ylabel("Count")
    ax1.set_title("Distribution of the cleaned soil-moisture signal", fontweight="bold")
    ax1.legend(fontsize=8)

    bp = ax2.boxplot(a, widths=0.5, patch_artist=True, showmeans=True)
    bp["boxes"][0].set_facecolor("#bbdefb")
    ax2.set_xticks([1])
    ax2.set_xticklabels(["moisture"])
    ax2.set_ylabel("% VWC")
    fig.savefig(FIGURES / "fig4_distribution.png")
    plt.close(fig)


def main() -> None:
    cols = ["soil_moisture_pct", "soil_temp_c", "air_temp_c", "air_humidity_pct",
            "soil_moisture_raw_pct"]
    ts, data = load(CLEAN_CSV, cols)

    stats = {c: describe(data[c]) for c in cols}
    stats["_meta"] = {
        "sampling_minutes": SAMPLE_MINUTES,
        "records": len(ts),
        "from": ts[0].strftime("%Y-%m-%d %H:%M"),
        "to": ts[-1].strftime("%Y-%m-%d %H:%M"),
        "denoise_summary": load_json(NOISE_JSON)["candidates"],
    }
    save_json(STATS_JSON, stats)

    fig_denoise(ts, data)
    fig_timeseries(ts, data)
    fig_distribution(data["soil_moisture_pct"])

    print("[analyze] descriptive statistics")
    for c in cols:
        s = stats[c]
        print(
            f"[analyze]   {c:22s} mean={s['mean']:7.2f} std={s['std']:6.2f} "
            f"min={s['min']:7.2f} max={s['max']:7.2f} cv={s['cv_pct']:5.1f}%"
        )
    print(f"[analyze] wrote {STATS_JSON.name} and 3 figures")


if __name__ == "__main__":
    main()
