"""Chapter 1 - burndown figure for the single two-week Sprint.

Usage
-----
    python src/plot_burndown.py
"""

from __future__ import annotations

import sys
import pathlib

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "agile"))

from common import fig  # noqa: E402
from sprint_data import BURNDOWN, SPRINT  # noqa: E402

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

C_IDEAL = "#9e9e9e"
C_ACTUAL = "#c62828"


def main() -> None:
    days = np.array([b[0] for b in BURNDOWN], float)
    actual = np.array([b[2] for b in BURNDOWN], float)
    dates = [b[1] for b in BURNDOWN]
    total = actual[0]
    ideal = total - (total / SPRINT["working_days"]) * days
    completed = -np.diff(np.concatenate([[total], actual]))

    f, ax = plt.subplots(figsize=(8.2, 3.9))
    ax.plot(days, ideal, color=C_IDEAL, lw=1.8, ls="--", label="Ideal remaining (estimated)")
    ax.plot(days, actual, color=C_ACTUAL, lw=2.2, marker="o", ms=4.5,
            label="Actual remaining (burnt down)")

    # highlight where the team burned faster / slower than planned
    ax.fill_between(days, ideal, actual, where=actual > ideal, color="#ffcdd2",
                    alpha=0.55, interpolate=True, label="Behind plan")
    ax.fill_between(days, ideal, actual, where=actual <= ideal, color="#c8e6c9",
                    alpha=0.55, interpolate=True, label="Ahead of plan")

    blocked = [b for b in BURNDOWN if "no probe" in b[3].lower()][0]
    ax.annotate(
        "no probe: public dataset adopted",
        xy=(blocked[0], blocked[2]),
        xytext=(blocked[0] + 1.2, blocked[2] + 9.5),
        fontsize=8,
        arrowprops=dict(arrowstyle="->", color="#424242", lw=0.9),
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#9e9e9e", lw=0.6),
    )

    ax.set_xlabel("Sprint day")
    ax.set_ylabel("Remaining effort (hours)")
    ax.set_title(
        "Sprint burndown chart - 60 h committed over 14 days (all tasks completed)",
        fontweight="bold",
    )
    ax.set_xlim(0, days.max())
    ax.set_ylim(-2, total + 6)
    ax.set_xticks(days[::2])
    ax.legend(fontsize=8, loc="upper right")

    txt = (
        f"total {total:.0f} h   |   sprint {SPRINT['start']} to {SPRINT['end']}   |   "
        f"mean {completed.mean():.1f} h/day"
    )
    ax.text(0.005, 0.02, txt, transform=ax.transAxes, fontsize=7.5, color="#424242")

    f.savefig(fig("fig5_burndown.png"))
    plt.close(f)

    print(f"[burndown] day 0 = {dates[0]}, day {int(days.max())} = {dates[-1]}")
    print(f"[burndown] remaining: {actual[0]:.0f} h -> {actual[-1]:.0f} h")
    print(f"[burndown] daily velocity (h): {np.round(completed, 1).tolist()}")
    print("[burndown] wrote figures/fig5_burndown.png")


if __name__ == "__main__":
    main()
