"""Synthetic zero-edge time-series generator (domain-agnostic)."""

from __future__ import annotations

import numpy as np
import pandas as pd


def make_zero_edge_series(
    n: int = 2000,
    seed: int = 42,
    publish_lag_sec: int = 180,
    decision_offset_sec: int = 60,
) -> pd.DataFrame:
    """Generate a pure random-walk series with zero true predictive edge.

    Columns:
      - event_time: when the underlying event occurred
      - available_time: when the bar/metric actually became observable in production
      - decision_time: when the system had to commit an action
      - price: pure random walk (no drift, no autocorrelation)
      - next_return: forward 1-step return (target to trade/predict)
    """
    rng = np.random.default_rng(seed)
    returns = rng.normal(loc=0.0, scale=0.008, size=n)
    price = 100.0 * np.exp(np.cumsum(returns))

    event_time = pd.date_range("2025-01-01 00:00:00", periods=n, freq="1min", tz="UTC")
    available_time = event_time + pd.Timedelta(seconds=publish_lag_sec)
    decision_time = event_time + pd.Timedelta(seconds=decision_offset_sec)

    df = pd.DataFrame(
        {
            "event_time": event_time,
            "available_time": available_time,
            "decision_time": decision_time,
            "price": price,
            "return_1m": pd.Series(price).pct_change().fillna(0.0).to_numpy(),
            "next_return": pd.Series(price).pct_change().shift(-1).fillna(0.0).to_numpy(),
        }
    )
    return df
