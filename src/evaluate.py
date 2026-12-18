"""Part 3 - model training, rolling 12-hour forecasting and evaluation.

Protocol
--------
* chronological split, no shuffling across the boundary:
      train = first 100 readings (50 h)
      test  = last  45 readings (22.5 h)
* four forecast origins inside the test window (0, 3, 6, 9 h);
  every model produces a 24-step (12 h) forecast from each origin
* all metrics are reported in physical units (% VWC)

Outputs
-------
out/model_metrics.json
figures/fig6_linear_forecast.png
figures/fig7_lstm_loss.png
figures/fig8_lstm_forecast.png
figures/fig9_model_comparison.png
figures/fig10_scatter.png
figures/fig11_horizon_error.png

Usage
-----
    python src/evaluate.py
"""

from __future__ import annotations

import time
from datetime import timedelta

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from common import METRICS_JSON, NOISE_JSON, OUT, SAMPLE_MINUTES, fig, load_json, save_json
from models import (
    HORIZON_STEPS,
    LinearAR,
    LinearTrend,
    LSTMForecaster,
    Persistence,
    load_norm,
    mae,
    mape,
    make_windows,
    r2,
    rmse,
)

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

C_PERSIST = "#9e9e9e"
C_TREND = "#8d6e63"
C_AR = "#1565c0"
C_LSTM = "#c62828"
C_TRUE = "#212121"

TRAIN_FRACTION = 0.70
N_ORIGINS = 4


def main() -> None:
    ts, y = load_norm()
    scaling = load_json(NOISE_JSON)["scaling"]["soil_moisture_pct"]
    lo, hi = scaling["min"], scaling["max"]

    def to_phys(v):
        return np.asarray(v) * (hi - lo) + lo

    y_phys = to_phys(y)

    n_train = int(len(y) * TRAIN_FRACTION)
    train, test = y[:n_train], y[n_train:]
    span = len(y) - n_train - HORIZON_STEPS - 1
    offsets = sorted({int(round(span * k / (N_ORIGINS - 1))) for k in range(N_ORIGINS)})
    origins = [n_train + k for k in offsets]

    # ------------------------------------------------------------------
    # train the learned models
    # ------------------------------------------------------------------
    t0 = time.perf_counter()
    # hyper-parameters chosen on the validation split by tools/tune_lstm.py;
    # three seeds are averaged afterwards because the validation set (10
    # windows) is too small to make a single run reliable.
    seeds = [7, 11, 23]
    lstms = []
    for s in seeds:
        m = LSTMForecaster(hidden=24, window=24, epochs=300, lr=0.02, batch=32, seed=s)
        m.fit(train)
        lstms.append(m)
    lstm = lstms[0]
    lstm_train_s = time.perf_counter() - t0

    ar = LinearAR(lags=4).fit(train)
    trend = LinearTrend(fit_window=48)
    persistence = Persistence()

    class Ensemble:
        name = "LSTM (3-seed ensemble)"

        def forecast(self, history, horizon):
            return np.mean([m.forecast(history, horizon) for m in lstms], axis=0)

    ensemble = Ensemble()

    models = [persistence, trend, ar, lstm, ensemble]
    labels = ["Persistence", "Linear trend", "Linear AR(4)", "LSTM (24)", "LSTM ensemble"]
    colours = [C_PERSIST, C_TREND, C_AR, C_LSTM, "#6a1b9a"]

    # ------------------------------------------------------------------
    # rolling 12-hour forecasts
    # ------------------------------------------------------------------
    forecasts: dict[str, list[np.ndarray]] = {m.name: [] for m in models}
    truths: list[np.ndarray] = []

    for o in origins:
        history = y[: o + 1]
        target = y[o + 1 : o + 1 + HORIZON_STEPS]
        truths.append(to_phys(target))
        for m in models:
            forecasts[m.name].append(to_phys(m.forecast(history, HORIZON_STEPS)))

    truth_all = np.concatenate(truths)

    metrics = {}
    for m, label in zip(models, labels):
        pred_all = np.concatenate(forecasts[m.name])
        per_origin_rmse = [rmse(t, p) for t, p in zip(truths, forecasts[m.name])]
        endpoint_err = [abs(t[-1] - p[-1]) for t, p in zip(truths, forecasts[m.name])]
        metrics[label] = {
            "rmse_pct": round(rmse(truth_all, pred_all), 4),
            "mae_pct": round(mae(truth_all, pred_all), 4),
            "mape_pct": round(mape(truth_all, pred_all), 3),
            "r2": round(r2(truth_all, pred_all), 4),
            "rmse_per_origin_pct": [round(v, 4) for v in per_origin_rmse],
            "abs_error_at_12h_pct": round(float(np.mean(endpoint_err)), 4),
        }

    # one-step-ahead quality of the autoregressive model on the test window
    ar_one = []
    for i in range(n_train, len(y)):
        ar_one.append(ar.forecast(y[:i], 1)[0])
    metrics["Linear AR(4)"]["one_step_rmse_pct"] = round(
        rmse(to_phys(y[n_train:]), to_phys(np.array(ar_one))), 4
    )

    payload = {
        "protocol": {
            "samples": int(len(y)),
            "train_points": n_train,
            "test_points": int(len(y) - n_train),
            "sampling_minutes": SAMPLE_MINUTES,
            "horizon_steps": HORIZON_STEPS,
            "horizon_hours": HORIZON_STEPS * SAMPLE_MINUTES / 60.0,
            "forecast_origins": [ts[o].strftime("%Y-%m-%d %H:%M") for o in origins],
            "scaling_min": lo,
            "scaling_max": hi,
        },
        "models": metrics,
        "training": {
            "lstm_seeds": seeds,
            "lstm_train_seconds": round(lstm_train_s, 2),
            "lstm_final_train_mse": [round(float(m.loss_history[-1]), 6) for m in lstms],
            "lstm_final_val_mse": [round(float(m.val_history[-1]), 6) for m in lstms],
            "lstm_params": int(sum(v.size for v in lstm.params.values())),
            "ar_train_rmse_norm": round(ar.train_rmse, 6),
            "ar_coefficients": [round(float(w), 5) for w in ar.w],
        },
    }
    save_json(METRICS_JSON, payload)

    # ------------------------------------------------------------------
    # forecast from the most recent observation (used by the web console)
    # ------------------------------------------------------------------
    last = len(y) - 1
    future_ts = [
        ts[last] + timedelta(minutes=SAMPLE_MINUTES * (k + 1)) for k in range(HORIZON_STEPS)
    ]
    latest = {
        "origin_timestamp": ts[last].strftime("%Y-%m-%d %H:%M"),
        "origin_moisture_pct": round(float(to_phys(y[last])), 2),
        "timestamps": [t.strftime("%Y-%m-%d %H:%M") for t in future_ts],
        "models": {},
        "metrics": metrics,
    }
    for m, lbl in zip(models, labels):
        vals = m.forecast(y[: last + 1], HORIZON_STEPS)
        latest["models"][lbl] = [round(float(v), 2) for v in to_phys(vals)]
    save_json(OUT / "latest_forecast.json", latest)

    # ------------------------------------------------------------------
    # figures
    # ------------------------------------------------------------------
    idx = np.arange(HORIZON_STEPS)
    hours = idx * SAMPLE_MINUTES / 60.0

    # fig6 - one representative origin, all models
    k = 0
    o = origins[k]
    hist = y_phys[max(0, o - 40) : o + 1]
    hist_t = ts[max(0, o - 40) : o + 1]
    fut_t = ts[o + 1 : o + 1 + HORIZON_STEPS]
    f6, ax = plt.subplots(figsize=(8.6, 3.8))
    ax.plot(hist_t, hist, color="#455a64", lw=1.4, label="Observed history")
    ax.plot(fut_t, truths[k], color=C_TRUE, lw=2.0, label="Actual (measured)")
    for m, lbl, c in zip(models, labels, colours):
        ax.plot(fut_t, forecasts[m.name][k], lw=1.6, ls="--", color=c, label=lbl)
    ax.axvline(ts[o], color="#9e9e9e", lw=0.9)
    ax.set_ylabel("Soil moisture (% VWC)")
    ax.set_xlabel("Date / time")
    ax.set_title(
        f"12-hour forecasts from {ts[o]:%d %b %H:%M} (test window)", fontweight="bold"
    )
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d %H:%M"))
    ax.legend(fontsize=8, ncol=3, loc="lower left")
    for lbl_ in ax.get_xticklabels():
        lbl_.set_rotation(20)
        lbl_.set_ha("right")
    f6.savefig(fig("fig6_linear_forecast.png"))
    plt.close(f6)

    # fig7 - LSTM learning curves
    f7, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.semilogy(lstm.loss_history, color=C_LSTM, lw=1.6, label="train MSE")
    ax.semilogy(lstm.val_history, color="#1565c0", lw=1.2, ls="--", label="validation MSE")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("MSE (normalised)")
    ax.set_title("LSTM training convergence", fontweight="bold")
    ax.legend(fontsize=8)
    f7.savefig(fig("fig7_lstm_loss.png"))
    plt.close(f7)

    # fig8 - LSTM forecast at the four origins
    f8, axes = plt.subplots(2, 2, figsize=(8.6, 5.6), sharex=False)
    for ax_, o_, t_, p_ in zip(axes.ravel(), origins, truths, forecasts[lstm.name]):
        hist_ = y_phys[max(0, o_ - 24) : o_ + 1]
        ax_.plot(range(-len(hist_) + 1, 1), hist_, color="#455a64", lw=1.2,
                 label="observed")
        ax_.plot(range(1, HORIZON_STEPS + 1), p_, color=C_LSTM, lw=1.8,
                 ls="--", label="LSTM forecast")
        ax_.plot(range(1, HORIZON_STEPS + 1), t_, color=C_TRUE, lw=1.6,
                 label="actual (measured)")
        ax_.set_title(f"origin {ts[o_]:%d %b %H:%M}", fontsize=9)
        ax_.set_xlabel("steps ahead (12 h = 24 steps)", fontsize=8)
        ax_.set_ylabel("% VWC", fontsize=8)
        ax_.tick_params(labelsize=8)
    axes.ravel()[0].legend(fontsize=7, loc="lower left")
    f8.suptitle("LSTM 12-hour forecasts at four rolling origins", fontweight="bold")
    f8.tight_layout()
    f8.savefig(fig("fig8_lstm_forecast.png"))
    plt.close(f8)

    # fig9 - metric comparison
    f9, axs = plt.subplots(1, 3, figsize=(9.6, 3.9))
    for ax_, key, title in zip(
        axs, ["rmse_pct", "mae_pct", "mape_pct"], ["RMSE (%)", "MAE (%)", "MAPE (%)"]
    ):
        vals = [metrics[l][key] for l in labels]
        bars = ax_.bar(labels, vals, color=colours, edgecolor="white")
        ax_.set_title(title, fontweight="bold")
        ax_.tick_params(axis="x", labelsize=8.5)
        plt.setp(ax_.get_xticklabels(), rotation=22, ha="right")
        for b, v in zip(bars, vals):
            ax_.text(b.get_x() + b.get_width() / 2, v, f"{v:.2f}",
                     ha="center", va="bottom", fontsize=7.5)
    f9.suptitle("12-hour forecast accuracy (lower is better)", fontweight="bold")
    f9.tight_layout()
    f9.savefig(fig("fig9_model_comparison.png"))
    plt.close(f9)

    # fig10 - predicted vs actual scatter
    f10, ax = plt.subplots(figsize=(4.6, 4.2))
    ax.scatter(truth_all, np.concatenate(forecasts[ar.name]), s=16, alpha=0.65,
               color=C_AR, label="Linear AR(4)")
    ax.scatter(truth_all, np.concatenate(forecasts[lstm.name]), s=16, alpha=0.65,
               color=C_LSTM, label="LSTM (24)")
    lims = [min(truth_all.min(), 25) - 1, truth_all.max() + 1]
    ax.plot(lims, lims, color="#616161", lw=1.0, ls=":")
    ax.set_xlabel("Actual (% VWC)")
    ax.set_ylabel("Predicted (% VWC)")
    ax.set_title("Predicted vs actual, all horizons", fontweight="bold")
    ax.legend(fontsize=8)
    f10.savefig(fig("fig10_scatter.png"))
    plt.close(f10)

    # fig11 - error growth with lead time
    f11, ax = plt.subplots(figsize=(6.4, 3.4))
    for m, lbl, c in zip(models, labels, colours):
        err = np.mean(
            [np.abs(t - p) for t, p in zip(truths, forecasts[m.name])], axis=0
        )
        ax.plot(hours, err, marker="o", ms=3, lw=1.5, color=c, label=lbl)
    ax.set_xlabel("Lead time (hours)")
    ax.set_ylabel("Mean absolute error (% VWC)")
    ax.set_title("Forecast error grows with lead time", fontweight="bold")
    ax.legend(fontsize=8)
    f11.savefig(fig("fig11_horizon_error.png"))
    plt.close(f11)

    # ------------------------------------------------------------------
    print("[evaluate] 12-hour rolling forecasts, % VWC")
    for lbl in labels:
        m = metrics[lbl]
        print(
            f"[evaluate]   {lbl:16s} RMSE={m['rmse_pct']:6.3f}  MAE={m['mae_pct']:6.3f}  "
            f"MAPE={m['mape_pct']:6.2f}%  R2={m['r2']:7.4f}  |err@12h|={m['abs_error_at_12h_pct']:6.3f}"
        )
    print(
        f"[evaluate] LSTM trained in {lstm_train_s:.1f}s, "
        f"{payload['training']['lstm_params']} parameters, "
        f"final train MSE={lstm.loss_history[-1]:.5f} (seed {seeds[0]})"
    )
    print("[evaluate] wrote model_metrics.json and 6 figures")


if __name__ == "__main__":
    main()
