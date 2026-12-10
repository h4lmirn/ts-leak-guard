"""Minimal time-series leak checker: prefix invariance + arrival lag assertion."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Callable, Sequence

import numpy as np
import pandas as pd


@dataclass
class PrefixViolation:
    cut_index: int
    column: str
    first_bad_row: int
    mismatched_rows: int
    max_abs_diff: float


@dataclass
class CheckReport:
    name: str
    passed: bool
    summary: str
    details: dict

    def to_dict(self) -> dict:
        return asdict(self)


def check_prefix_invariance(
    feature_fn: Callable[[pd.DataFrame], pd.DataFrame],
    df: pd.DataFrame,
    cut_ratios: Sequence[float] = (0.5, 0.75, 0.9),
    atol: float = 1e-12,
    exclude_cols: Sequence[str] = ("event_time", "available_time", "decision_time", "next_return"),
) -> CheckReport:
    """Fail if appending future rows changes any past row's feature value.

    A causal feature pipeline f(D) must satisfy:
      f(D[:t]) == f(D)[:t]   for every prefix length t.
    """
    full = feature_fn(df.copy())
    feature_cols = [c for c in full.columns if c not in exclude_cols]

    violations: list[PrefixViolation] = []
    n = len(df)

    for ratio in cut_ratios:
        cut = int(n * ratio)
        if cut <= 1 or cut >= n:
            continue
        partial = feature_fn(df.iloc[:cut].copy())
        for col in feature_cols:
            if col not in partial.columns:
                continue
            a = pd.to_numeric(full[col].iloc[:cut], errors="coerce").to_numpy(dtype=float)
            b = pd.to_numeric(partial[col], errors="coerce").to_numpy(dtype=float)

            nan_mismatch = np.isnan(a) ^ np.isnan(b)
            both_valid = (~np.isnan(a)) & (~np.isnan(b))
            diffs = np.zeros_like(a, dtype=float)
            diffs[both_valid] = np.abs(a[both_valid] - b[both_valid])
            val_mismatch = both_valid & (diffs > atol)
            bad = nan_mismatch | val_mismatch

            if np.any(bad):
                bad_idx = np.flatnonzero(bad)
                max_diff = float(np.max(diffs[both_valid])) if np.any(both_valid) else float("inf")
                violations.append(
                    PrefixViolation(
                        cut_index=cut,
                        column=str(col),
                        first_bad_row=int(bad_idx[0]),
                        mismatched_rows=int(len(bad_idx)),
                        max_abs_diff=max_diff,
                    )
                )

    if violations:
        worst = max(violations, key=lambda v: v.mismatched_rows)
        return CheckReport(
            name="prefix_invariance",
            passed=False,
            summary=(
                f"{len(violations)} prefix violation(s). "
                f"Worst: col='{worst.column}' cut={worst.cut_index} "
                f"first_row={worst.first_bad_row} mismatched={worst.mismatched_rows} "
                f"max_abs_diff={worst.max_abs_diff:.3e}"
            ),
            details={"violations": [asdict(v) for v in violations]},
        )

    return CheckReport(
        name="prefix_invariance",
        passed=True,
        summary=f"0 violations across {len(feature_cols)} feature col(s) and cuts={list(cut_ratios)}",
        details={"checked_columns": feature_cols, "cut_ratios": list(cut_ratios)},
    )


def check_available_time(
    df: pd.DataFrame,
    available_col: str = "available_time",
    decision_col: str = "decision_time",
) -> CheckReport:
    """Fail if any row uses data whose available_time is after decision_time."""
    delta_sec = (df[available_col] - df[decision_col]).dt.total_seconds()
    bad_mask = delta_sec > 0
    bad_count = int(bad_mask.sum())

    if bad_count > 0:
        max_lag = float(delta_sec[bad_mask].max())
        return CheckReport(
            name="available_time_lag",
            passed=False,
            summary=(
                f"{bad_count}/{len(df)} rows read data before arrival "
                f"(max_unobserved_lag={max_lag:.0f}s)"
            ),
            details={"violated_rows": bad_count, "total_rows": len(df), "max_lag_sec": max_lag},
        )

    return CheckReport(
        name="available_time_lag",
        passed=True,
        summary=f"all {len(df)} rows satisfy {available_col} <= {decision_col}",
        details={"violated_rows": 0, "total_rows": len(df)},
    )
