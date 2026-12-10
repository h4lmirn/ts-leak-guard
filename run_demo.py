"""Run the zero-edge leak reproduction demo (Before -> Check -> After)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from leak_checker import check_available_time, check_prefix_invariance
from pipelines import build_fixed_features, build_leaky_features, run_backtest
from render_chart import render_before_after_svg
from synthetic_data import make_zero_edge_series

# Muted semantic ANSI only (no neon, no emoji)
RED = "\x1b[31m"
GREEN = "\x1b[32m"
DIM = "\x1b[90m"
RESET = "\x1b[0m"


def _fmt_status(passed: bool, use_color: bool) -> str:
    tag = "PASS" if passed else "FAIL"
    if not use_color:
        return f"[{tag}]"
    color = GREEN if passed else RED
    return f"{color}[{tag}]{RESET}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Time-series leak reproduction and prefix-invariance checker demo.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit machine-readable JSON to stdout.")
    parser.add_argument("--no-chart", action="store_true", help="Skip writing before_after.svg.")
    parser.add_argument("--out", default="before_after.svg", help="Output SVG path.")
    args = parser.parse_args()

    df = make_zero_edge_series(n=2000, seed=42, publish_lag_sec=180, decision_offset_sec=60)

    # BEFORE (leaky)
    leaky_df = build_leaky_features(df)
    leaky_bt = run_backtest(leaky_df)
    leaky_prefix = check_prefix_invariance(build_leaky_features, df)
    leaky_lag = check_available_time(leaky_df)

    # AFTER (fixed)
    fixed_df = build_fixed_features(df, lag_steps=3)
    fixed_bt = run_backtest(fixed_df)
    fixed_prefix = check_prefix_invariance(lambda d: build_fixed_features(d, lag_steps=3), df)
    fixed_lag = check_available_time(fixed_df.dropna(subset=["available_time"]))

    out_path = Path(args.out)
    if not args.no_chart:
        render_before_after_svg(
            leaky_res=leaky_bt,
            fixed_res=fixed_bt,
            leaky_prefix_summary=leaky_prefix.summary,
            leaky_lag_summary=leaky_lag.summary,
            out_path=out_path,
        )

    payload = {
        "data": {"rows": len(df), "seed": 42, "true_edge": 0.0},
        "before_leaky": {
            "total_return": round(leaky_bt["total_return"], 6),
            "sharpe": round(leaky_bt["sharpe"], 4),
            "win_rate": round(leaky_bt["win_rate"], 4),
            "n_trades": leaky_bt["n_trades"],
            "checks": [leaky_prefix.to_dict(), leaky_lag.to_dict()],
        },
        "after_fixed": {
            "total_return": round(fixed_bt["total_return"], 6),
            "sharpe": round(fixed_bt["sharpe"], 4),
            "win_rate": round(fixed_bt["win_rate"], 4),
            "n_trades": fixed_bt["n_trades"],
            "checks": [fixed_prefix.to_dict(), fixed_lag.to_dict()],
        },
        "chart_path": None if args.no_chart else str(out_path),
    }

    if args.as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    use_color = sys.stdout.isatty()
    dim = DIM if use_color else ""
    rst = RESET if use_color else ""

    print(f"{dim}data: synthetic random walk (n={len(df)}, seed=42, true_edge=0.0){rst}\n")

    print("BEFORE (leaky_pipeline)")
    print(
        f"  backtest : return={leaky_bt['total_return']*100:+.2f}%  "
        f"sharpe={leaky_bt['sharpe']:.2f}  "
        f"win_rate={leaky_bt['win_rate']*100:.1f}%  "
        f"trades={leaky_bt['n_trades']}"
    )
    print(f"  prefix   : {_fmt_status(leaky_prefix.passed, use_color)} {leaky_prefix.summary}")
    print(f"  lag      : {_fmt_status(leaky_lag.passed, use_color)} {leaky_lag.summary}\n")

    print("AFTER (fixed_pipeline)")
    print(
        f"  backtest : return={fixed_bt['total_return']*100:+.2f}%  "
        f"sharpe={fixed_bt['sharpe']:.2f}  "
        f"win_rate={fixed_bt['win_rate']*100:.1f}%  "
        f"trades={fixed_bt['n_trades']}"
    )
    print(f"  prefix   : {_fmt_status(fixed_prefix.passed, use_color)} {fixed_prefix.summary}")
    print(f"  lag      : {_fmt_status(fixed_lag.passed, use_color)} {fixed_lag.summary}\n")

    if not args.no_chart:
        print(f"{dim}chart: {out_path}{rst}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
