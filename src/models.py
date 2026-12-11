"""Part 3 - prediction models.

Four predictors are implemented, all of them dependency free (numpy only) so
that the same code runs from the Raspberry Pi up to the workstation:

1. ``Persistence``      - naive baseline, y(t+k) = y(t)
2. ``LinearTrend``      - simple linear regression of moisture on time, fitted on
                          the most recent window and extrapolated
3. ``LinearAR``         - multiple linear regression on 2 h of lagged moisture
                          values (autoregressive model), used recursively
4. ``LSTMForecaster``   - a lightweight LSTM (16 units) written from scratch with
                          analytic back-propagation through time and Adam

All models are single-step predictors except the two linear baselines that are
defined on the horizon directly; the recursive models are rolled forward 24
steps to produce a 12-hour forecast (24 x 30 min).
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import datetime

import numpy as np

from common import NORM_CSV, SAMPLE_MINUTES

HORIZON_STEPS = 24                      # 12 hours at 30-minute sampling
STEP_HOURS = SAMPLE_MINUTES / 60.0


# ---------------------------------------------------------------------------
# data loading
# ---------------------------------------------------------------------------
def load_norm() -> tuple[list[datetime], np.ndarray]:
    with NORM_CSV.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    ts = [datetime.strptime(r["timestamp"], "%Y-%m-%d %H:%M:%S") for r in rows]
    y = np.array([float(r["soil_moisture_pct"]) for r in rows])
    return ts, y


def make_windows(series: np.ndarray, length: int) -> tuple[np.ndarray, np.ndarray]:
    """(n, length, 1) input windows and (n, 1) next-step targets."""
    n = len(series) - length
    X = np.stack([series[i : i + length] for i in range(n)])[..., None]
    y = series[length:][:, None]
    return X, y


def make_horizon_windows(
    series: np.ndarray, length: int, horizon: int
) -> tuple[np.ndarray, np.ndarray]:
    """(n, length, 1) input windows and (n, horizon) direct targets."""
    n = len(series) - length - horizon + 1
    X = np.stack([series[i : i + length] for i in range(n)])[..., None]
    Y = np.stack([series[i + length : i + length + horizon] for i in range(n)])
    return X, Y


# ---------------------------------------------------------------------------
# metrics
# ---------------------------------------------------------------------------
def rmse(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.sqrt(np.mean((a - b) ** 2)))


def mae(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.mean(np.abs(a - b)))


def mape(a, b, eps: float = 1e-6) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.mean(np.abs((a - b) / np.maximum(np.abs(a), eps))) * 100)


def r2(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    ss_res = float(np.sum((a - b) ** 2))
    ss_tot = float(np.sum((a - np.mean(a)) ** 2))
    return 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")


# ---------------------------------------------------------------------------
# 1. persistence
# ---------------------------------------------------------------------------
class Persistence:
    name = "Persistence (baseline)"

    def forecast(self, history: np.ndarray, horizon: int) -> np.ndarray:
        return np.full(horizon, history[-1])


# ---------------------------------------------------------------------------
# 2. simple linear trend
# ---------------------------------------------------------------------------
class LinearTrend:
    """y = a + b * t fitted by ordinary least squares on a recent window."""

    name = "Linear regression (time trend)"

    def __init__(self, fit_window: int = 48):
        self.fit_window = fit_window
        self.coef_: tuple[float, float] | None = None

    def forecast(self, history: np.ndarray, horizon: int) -> np.ndarray:
        h = history[-self.fit_window :]
        t = np.arange(h.size, dtype=float)
        A = np.column_stack([np.ones_like(t), t])
        (a, b), *_ = np.linalg.lstsq(A, h, rcond=None)
        self.coef_ = (float(a), float(b))
        k = np.arange(1, horizon + 1) + (h.size - 1)
        return a + b * k


# ---------------------------------------------------------------------------
# 3. autoregressive linear regression
# ---------------------------------------------------------------------------
class LinearAR:
    """y[t+1] = w0 + sum_i w_i * y[t-i]   (i = 0..p-1), recursive multi-step."""

    def __init__(self, lags: int = 4):
        self.lags = lags
        self.w: np.ndarray | None = None
        self.train_rmse: float = float("nan")

    name = "Linear regression (AR, p=4)"

    def _design(self, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        rows, targets = [], []
        for t in range(self.lags - 1, len(y) - 1):
            rows.append([1.0, *y[t - self.lags + 1 : t + 1][::-1]])
            targets.append(y[t + 1])
        return np.asarray(rows), np.asarray(targets)

    def fit(self, y: np.ndarray) -> "LinearAR":
        A, b = self._design(y)
        self.w, *_ = np.linalg.lstsq(A, b, rcond=None)
        self.train_rmse = rmse(b, A @ self.w)
        return self

    def forecast(self, history: np.ndarray, horizon: int) -> np.ndarray:
        assert self.w is not None, "call fit() first"
        buf = list(history[-self.lags :][::-1])          # newest first
        out = []
        for _ in range(horizon):
            x = np.array([1.0, *buf[: self.lags]])
            yhat = float(x @ self.w)
            out.append(yhat)
            buf = [yhat, *buf[:-1]]
        return np.asarray(out)


# ---------------------------------------------------------------------------
# 4. lightweight LSTM (numpy, analytic BPTT + Adam)
# ---------------------------------------------------------------------------
def _sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))


@dataclass
class LSTMForecaster:
    """Single-layer LSTM encoder with a direct multi-horizon read-out.

    The network reads a 12-hour window of normalised soil moisture and emits
    the whole 12-hour forecast (24 values) in one shot.  Predicting the horizon
    directly instead of rolling a one-step model forward keeps the error from
    compounding and is what makes a 16-unit LSTM usable on this data volume.

    Deliberately small (16 hidden units, ~1.4 k parameters) so that it fits
    comfortably on a Raspberry Pi and trains in a few seconds on ~100 readings.
    """

    hidden: int = 16
    window: int = 24
    horizon: int = HORIZON_STEPS
    epochs: int = 600
    lr: float = 0.01
    batch: int = 8
    seed: int = 7
    diff_mode: bool = True          # model first differences (stationary target)
    name = "LSTM (16 units, direct 12 h)"

    params: dict = field(default_factory=dict)
    loss_history: list = field(default_factory=list)
    val_history: list = field(default_factory=list)
    diff_mu: float = 0.0
    diff_sigma: float = 1.0

    # -- parameter handling -------------------------------------------------
    def _init_params(self, rng) -> None:
        H = self.hidden
        s = 1.0 / np.sqrt(H)
        self.params = {
            "Wx": rng.uniform(-s, s, (4 * H, 1)),
            "Wh": rng.uniform(-s, s, (4 * H, H)),
            "b": np.concatenate(
                [
                    np.zeros((H, 1)),
                    np.ones((H, 1)),      # forget-gate bias starts at 1
                    np.zeros((H, 1)),
                    np.zeros((H, 1)),
                ]
            ),
            "Wy": rng.uniform(-s, s, (self.horizon, H)),
            "by": np.zeros((self.horizon, 1)),
        }

    # -- forward / backward -------------------------------------------------
    def _forward(self, X: np.ndarray):
        """X: (B, T, 1) -> forecast (B, horizon) and cache."""
        P = self.params
        B, T, _ = X.shape
        H = self.hidden
        h = np.zeros((B, H))
        c = np.zeros((B, H))
        cache = []
        for t in range(T):
            x = X[:, t, :]                      # (B,1)
            z = x @ P["Wx"].T + h @ P["Wh"].T + P["b"].T   # (B,4H)
            i = _sigmoid(z[:, :H])
            f = _sigmoid(z[:, H : 2 * H])
            g = np.tanh(z[:, 2 * H : 3 * H])
            o = _sigmoid(z[:, 3 * H :])
            c_prev = c
            c = f * c_prev + i * g
            tc = np.tanh(c)
            h_prev = h
            h = o * tc
            cache.append((x, h_prev, c_prev, i, f, g, o, tc))
        yhat = h @ P["Wy"].T + P["by"].T        # (B,horizon)
        return yhat, (cache, h)

    def _backward(self, cache, dY: np.ndarray):
        P = self.params
        steps, h_last = cache
        H = self.hidden
        dWx = np.zeros_like(P["Wx"]); dWh = np.zeros_like(P["Wh"])
        db = np.zeros_like(P["b"])
        dWy = dY.T @ h_last                     # (horizon,H)
        dby = dY.sum(axis=0, keepdims=True).T   # (horizon,1)
        dh_next = dY @ P["Wy"]                  # (B,H)
        dc_next = np.zeros_like(dh_next)

        for t in reversed(range(len(steps))):
            x, h_prev, c_prev, i, f, g, o, tc = steps[t]
            do = dh_next * tc
            dc = dc_next + dh_next * o * (1 - tc ** 2)
            di = dc * g
            df = dc * c_prev
            dg = dc * i
            dc_next = dc * f
            dz = np.concatenate(
                [
                    di * i * (1 - i),
                    df * f * (1 - f),
                    dg * (1 - g ** 2),
                    do * o * (1 - o),
                ],
                axis=1,
            )                                   # (B,4H)
            dWx += dz.T @ x
            dWh += dz.T @ h_prev
            db += dz.sum(axis=0, keepdims=True).T
            dh_next = dz @ P["Wh"]
        return {"Wx": dWx, "Wh": dWh, "b": db, "Wy": dWy, "by": dby}

    # -- training -----------------------------------------------------------
    def fit(self, series: np.ndarray, val_fraction: float = 0.2) -> "LSTMForecaster":
        target = self._transform(series, fit_stats=True)
        X, Y = make_horizon_windows(target, self.window, self.horizon)
        n_val = max(1, int(len(X) * val_fraction))
        Xtr, Ytr = X[:-n_val], Y[:-n_val]
        Xva, Yva = X[-n_val:], Y[-n_val:]

        rng = np.random.default_rng(self.seed)
        self._init_params(rng)

        m = {k: np.zeros_like(v) for k, v in self.params.items()}
        v = {k: np.zeros_like(v) for k, v in self.params.items()}
        b1, b2, eps = 0.9, 0.999, 1e-8
        step = 0
        self.loss_history, self.val_history = [], []
        n = len(Xtr)

        for epoch in range(self.epochs):
            order = rng.permutation(n)
            epoch_loss = 0.0
            for start in range(0, n, self.batch):
                idx = order[start : start + self.batch]
                xb, yb = Xtr[idx], Ytr[idx]
                yhat, cache = self._forward(xb)
                err = yhat - yb
                epoch_loss += float(np.mean(err ** 2)) * len(idx)
                grads = self._backward(cache, 2.0 * err / (len(idx) * err.shape[1]))
                norm = np.sqrt(sum(float(np.sum(g_ ** 2)) for g_ in grads.values()))
                if norm > 5.0:
                    grads = {k: g_ * (5.0 / norm) for k, g_ in grads.items()}
                step += 1
                for k in self.params:
                    m[k] = b1 * m[k] + (1 - b1) * grads[k]
                    v[k] = b2 * v[k] + (1 - b2) * grads[k] ** 2
                    mhat = m[k] / (1 - b1 ** step)
                    vhat = v[k] / (1 - b2 ** step)
                    self.params[k] -= self.lr * mhat / (np.sqrt(vhat) + eps)

            self.loss_history.append(epoch_loss / n)
            yv, _ = self._forward(Xva)
            self.val_history.append(float(np.mean((yv - Yva) ** 2)))
        return self

    # -- inference ----------------------------------------------------------
    def _transform(self, series: np.ndarray, fit_stats: bool = False) -> np.ndarray:
        """First differences, standardised with training statistics."""
        if not self.diff_mode:
            return series
        d = np.diff(series)
        if fit_stats:
            self.diff_mu = float(np.mean(d))
            self.diff_sigma = float(np.std(d, ddof=1)) or 1.0
        return (d - self.diff_mu) / self.diff_sigma

    def forecast(self, history: np.ndarray, horizon: int | None = None) -> np.ndarray:
        """`history` is the level series; the returned values are levels."""
        horizon = self.horizon if horizon is None else horizon
        target = self._transform(history)
        X = np.asarray(target[-self.window :], float).reshape(1, -1, 1)
        yhat, _ = self._forward(X)
        delta = yhat.ravel()[:horizon]
        if not self.diff_mode:
            return delta
        delta = delta * self.diff_sigma + self.diff_mu
        return history[-1] + np.cumsum(delta)

    def training_mse(self) -> float:
        return float(self.loss_history[-1]) if self.loss_history else float("nan")
