"""Block diagrams used in the report (Figure 1 and Figure 2).

Drawn with matplotlib primitives so the report can be regenerated without any
external drawing tool.

Usage
-----
    python src/plot_diagrams.py
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from common import fig

plt.rcParams.update(
    {"font.family": "DejaVu Sans", "font.size": 9, "figure.dpi": 200,
     "savefig.dpi": 200, "savefig.bbox": "tight"}
)


def box(ax, x, y, w, h, title, sub=None, fc="#e3f2fd", ec="#1565c0"):
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.02,rounding_size=0.06",
            linewidth=1.2, edgecolor=ec, facecolor=fc,
        )
    )
    ax.text(x + w / 2, y + h * (0.62 if sub else 0.5), title, ha="center",
            va="center", fontsize=9, fontweight="bold", color="#0d47a1")
    if sub:
        ax.text(x + w / 2, y + h * 0.27, sub, ha="center", va="center",
                fontsize=7.2, color="#37474f")


def arrow(ax, p1, p2, color="#455a64"):
    ax.add_patch(
        FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=12,
                        linewidth=1.1, color=color, shrinkA=2, shrinkB=2)
    )


def architecture() -> None:
    f, ax = plt.subplots(figsize=(9.2, 4.0))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.4)
    ax.axis("off")

    # --- hardware layer -------------------------------------------------
    box(ax, 0.15, 2.55, 1.75, 1.15, "Soil moisture", "1-min readings\n(pot, 97 days)", fc="#fff8e1", ec="#f9a825")
    box(ax, 2.25, 2.55, 1.75, 1.15, "Arduino", "logger\n(Node-RED)", fc="#fff8e1", ec="#f9a825")
    box(ax, 4.35, 2.35, 2.1, 1.55, "Public dataset", "Mendeley Data\n97 days", fc="#e8f5e9", ec="#2e7d32")
    box(ax, 6.85, 2.55, 1.55, 1.15, "DHT11 / DS18B", "air RH, T\nsoil T", fc="#fff8e1", ec="#f9a825")

    arrow(ax, (1.9, 3.12), (2.25, 3.12))
    arrow(ax, (4.0, 3.12), (4.35, 3.12))
    arrow(ax, (6.85, 3.12), (6.45, 3.12))

    # --- data / model layer ---------------------------------------------
    box(ax, 0.15, 0.72, 1.9, 1.05, "Raw CSV", "4,656 rows\n97 days @ 30 min", fc="#eceff1", ec="#546e7a")
    box(ax, 2.4, 0.72, 2.0, 1.05, "Pre-processing", "gap filling\nmedian + MA, min-max", fc="#e3f2fd", ec="#1565c0")
    box(ax, 4.75, 0.72, 1.65, 1.05, "Feature split", "70 / 30\nchronological", fc="#e3f2fd", ec="#1565c0")
    box(ax, 6.75, 0.72, 1.6, 1.05, "Models", "trend, AR(4),\nLSTM", fc="#f3e5f5", ec="#6a1b9a")
    box(ax, 8.65, 0.72, 1.2, 1.05, "Outputs", "12-h forecast\n+ metrics", fc="#fce4ec", ec="#c62828")

    arrow(ax, (5.4, 2.35), (5.4, 1.77), color="#2e7d32")
    arrow(ax, (2.05, 1.24), (2.4, 1.24))
    arrow(ax, (4.4, 1.24), (4.75, 1.24))
    arrow(ax, (6.4, 1.24), (6.75, 1.24))
    arrow(ax, (8.35, 1.24), (8.65, 1.24))

    ax.text(0.15, 3.95, "Sensing path (public dataset)", fontsize=8.5, color="#f9a825", fontweight="bold")
    ax.text(0.15, 2.02, "Software layer (Part 3)", fontsize=8.5, color="#1565c0", fontweight="bold")
    ax.set_title("System architecture of the moisture-sensing and forecasting pipeline",
                 fontweight="bold", fontsize=10.5)
    f.savefig(fig("fig1_architecture.png"))
    plt.close(f)


def wiring() -> None:
    f, ax = plt.subplots(figsize=(7.8, 3.9))
    ax.set_xlim(0, 9.6)
    ax.set_ylim(0.6, 4.9)
    ax.axis("off")

    pi = (0.35, 1.05, 1.75, 3.15)
    adc = (4.05, 1.05, 1.95, 3.15)
    sen = (7.55, 1.55, 1.75, 2.15)
    for (x, y, w, h), col, ec in ((pi, "#e8f5e9", "#2e7d32"),
                                  (adc, "#fff8e1", "#f9a825"),
                                  (sen, "#fff8e1", "#f9a825")):
        ax.add_patch(plt.Rectangle((x, y), w, h, facecolor=col, edgecolor=ec, lw=1.2))

    ax.text(pi[0] + pi[2] / 2, 4.45, "Raspberry Pi 4\n40-pin header", ha="center",
            fontsize=8.5, fontweight="bold", color="#1b5e20")
    ax.text(adc[0] + adc[2] / 2, 4.45, "MCP3008", ha="center", fontsize=8.5,
            fontweight="bold", color="#e65100")
    ax.text(sen[0] + sen[2] / 2, 4.15, "FC-28", ha="center", fontsize=8.5,
            fontweight="bold", color="#e65100")
    ax.text(adc[0] + adc[2] / 2, 1.35, "10-bit SPI ADC", ha="center", fontsize=7.5,
            color="#5d4037")
    ax.text(sen[0] + sen[2] / 2, 2.0, "soil moisture\nprobe", ha="center", fontsize=7.5,
            color="#5d4037")

    spi = [("SCLK   (GP11)", 3.55, "CLK"), ("MOSI   (GP10)", 3.05, "DIN"),
           ("MISO   (GP9)", 2.55, "DOUT"), ("CE0    (GP8)", 2.05, "CS/SHDN")]
    for pi_name, y, adc_name in spi:
        ax.plot([pi[0] + pi[2], adc[0]], [y, y], color="#1565c0", lw=1.1)
        ax.text(pi[0] + 0.12, y, pi_name, fontsize=6.8, va="center", ha="left")
        ax.text(adc[0] + 0.12, y, adc_name, fontsize=6.8, va="center", ha="left")
    ax.text((pi[0] + pi[2] + adc[0]) / 2, 3.78, "SPI0", fontsize=7, color="#1565c0",
            ha="center")

    # analog signal
    ax.plot([adc[0] + adc[2], sen[0]], [2.55, 2.55], color="#c62828", lw=1.6)
    ax.text(adc[0] + adc[2] - 0.1, 2.72, "CH0", fontsize=7, color="#c62828", ha="right")
    ax.text(sen[0] + 0.12, 2.55, "AO", fontsize=6.8, va="center", ha="left")
    ax.text(sen[0] + 0.12, 3.05, "VCC", fontsize=6.8, va="center", ha="left")
    ax.text(sen[0] + 0.12, 3.35, "GND", fontsize=6.8, va="center", ha="left")

    ax.text(0.35, 0.78,
            "VDD and VREF of the ADC and VCC of the sensor are fed from the Pi 3V3 rail; "
            "AGND / DGND and the sensor GND are common with the Pi GND.",
            fontsize=6.8, color="#37474f")
    ax.set_title("Wiring: FC-28 analogue output -> MCP3008 channel 0 -> Raspberry Pi (SPI0, CE0)",
                 fontweight="bold", fontsize=9.5)
    f.savefig(fig("fig1b_wiring.png"))
    plt.close(f)


if __name__ == "__main__":
    architecture()
    wiring()
    print("[diagrams] wrote figures/fig1_architecture.png, figures/fig1b_wiring.png")
