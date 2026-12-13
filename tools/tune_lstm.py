"""Scratch hyper-parameter search for the LSTM (validation split only).

Not part of the deliverable pipeline; used once to pick the configuration that
is hard-coded in evaluate.py.
"""
import itertools
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import numpy as np

from models import LSTMForecaster, load_norm

_, y = load_norm()
train = y[:100]

results = []
for hidden, window, epochs, lr in itertools.product([16, 24], [24, 48], [400, 800, 1500], [0.01, 0.02]):
    m = LSTMForecaster(hidden=hidden, window=window, epochs=epochs, lr=lr, batch=8)
    m.fit(train)
    results.append((m.val_history[-1], hidden, window, epochs, lr, m.loss_history[-1]))
    print(f"val={m.val_history[-1]:.5f} train={m.loss_history[-1]:.5f} "
          f"hidden={hidden} window={window} epochs={epochs} lr={lr}")

results.sort()
print("\nBEST:")
for r in results[:5]:
    print(f"  val={r[0]:.5f} hidden={r[1]} window={r[2]} epochs={r[3]} lr={r[4]}")
