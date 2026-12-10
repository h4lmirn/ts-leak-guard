"""Before (leaky) vs After (fixed) pipelines on the exact same zero-edge data."""

from __future__ import annotations

import numpy as np
import pandas as pd


def build_leaky_features(df: pd.DataFrame) -> pd.DataFrame:
    """Typical AI-written feature code that looks date-split safe but leaks future rows.

    Hidden bugs:
      1. Centered rolling mean (center=True) silently pulls future prices into past rows.
      2. Full-series z-score normalization leaks global mean/std into every past row.
      3. Uses current-row price even though available_time > decision_time (arrival lag ignored).
    """
    out = df.copy()
    smooth = out["price"].rolling(window=5, center=True, min_periods=1).mean()
    out["smooth_gap"] = (smooth - out["price"]) / out["price"]
    out["z_gap"] = (out["smooth_gap"] - out["smooth_gap"].mean()) / (out["smooth_gap"].std() + 1e-12)
    return out


def build_fixed_features(df: pd.DataFrame, lag_steps: int = 3) -> pd.DataFrame:
    """Causal fix: backward-only rolling, expanding normalization, and explicit arrival lag."""
    out = df.copy()
    # Shift by arrival lag so every feature uses only data available before decision_time.
    out["available_time"] = out["available_time"].shift(lag_steps)
    obs_price = out["price"].shift(lag_steps)

    smooth = obs_price.rolling(window=5, center=False, min_periods=5).mean()
    out["smooth_gap"] = (smooth - obs_price) / obs_price

    exp_mean = out["smooth_gap"].expanding(min_periods=30).mean()
    exp_std = out["smooth_gap"].expanding(min_periods=30).std()
    out["z_gap"] = (out["smooth_gap"] - exp_mean) / (exp_std + 1e-12)
    return out


def run_backtest(feat_df: pd.DataFrame, train_ratio: float = 0.6) -> dict:
    """Simple date-split backtest on the out-of-sample tail."""
    split = int(len(feat_df) * train_ratio)
    train = feat_df.iloc[:split].dropna(subset=["z_gap"])
    test = feat_df.iloc[split:].dropna(subset=["z_gap"]).copy()

    # Pick sign on train split only (looks clean on paper!)
    corr = float(np.corrcoef(train["z_gap"], train["next_return"])[0, 1])
    direction = 1.0 if corr >= 0 else -1.0

    # Position scaled to 0.25x so fake returns land in a dangerously believable +60%..+120% band
    pos = np.where(np.abs(test["z_gap"]) > 0.5, np.sign(test["z_gap"]) * direction * 0.25, 0.0)
    pnl = pos * test["next_return"].to_numpy()
    equity = np.cumprod(1.0 + pnl) - 1.0

    mean_r = float(np.mean(pnl))
    std_r = float(np.std(pnl, ddof=1)) + 1e-12
    sharpe = float((mean_r / std_r) * np.sqrt(len(pnl)))
    win_rate = float(np.mean(pnl[pos != 0] > 0)) if np.any(pos != 0) else 0.0
    total_return = float(equity[-1]) if len(equity) else 0.0

    return {
        "equity_curve": equity,
        "total_return": total_return,
        "sharpe": sharpe,
        "win_rate": win_rate,
        "n_trades": int(np.sum(pos != 0)),
        "n_test_bars": int(len(test)),
    }
