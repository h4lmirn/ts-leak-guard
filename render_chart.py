"""Raw industrial / anti-template SVG chart renderer (zero external deps).

Colors pulled unedited from external random complement pair (thecolorapi.com):
  - #D98726 (Brandy Punch) : leaky backtest ("fake holy grail")
  - #3A88E5 (Royal Blue)   : fixed causal backtest (real zero-edge reality)

Intentionally breaks AI-slop "good design" rules:
  - Pure #FFFFFF graph paper with dense vertical + horizontal gridlines
  - Heavy 2px solid black border on all 4 sides
  - Zero border-radius, zero gradients, zero shadows, raw tabular readout
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

COLOR_LEAKY = "#D98726"  # Brandy Punch (external random pair)
COLOR_FIXED = "#3A88E5"  # Royal Blue (external random pair)


def _polyline(xs: np.ndarray, ys: np.ndarray) -> str:
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))


def render_before_after_svg(
    leaky_res: dict,
    fixed_res: dict,
    leaky_prefix_summary: str,
    leaky_lag_summary: str,
    out_path: Path,
) -> None:
    w, h = 1120, 680
    # Plot box inside rigid graph paper
    px0, py0, pw, ph = 84, 118, 996, 420
    px1, py1 = px0 + pw, py0 + ph

    eq_l = np.asarray(leaky_res["equity_curve"], dtype=float) * 100.0
    eq_f = np.asarray(fixed_res["equity_curve"], dtype=float) * 100.0
    n = min(len(eq_l), len(eq_f))
    eq_l = eq_l[:n]
    eq_f = eq_f[:n]

    y_min_raw = min(float(np.min(eq_l)), float(np.min(eq_f)), -10.0)
    y_max_raw = max(float(np.max(eq_l)), float(np.max(eq_f)), 20.0)
    span = max(y_max_raw - y_min_raw, 20.0)
    # Pick a clean major tick step (5, 10, 20, 25, 50, 100...) for ~6-8 major ticks
    raw_step = span / 6.0
    for cand in (5.0, 10.0, 20.0, 25.0, 50.0, 100.0, 200.0, 500.0):
        if raw_step <= cand:
            major_step = cand
            break
    else:
        major_step = 500.0
    minor_step = major_step / 4.0

    y_min = np.floor((y_min_raw - span * 0.14) / major_step) * major_step
    y_max = np.ceil((y_max_raw + span * 0.12) / major_step) * major_step

    def sx(i: np.ndarray) -> np.ndarray:
        return px0 + (i / max(n - 1, 1)) * pw

    def sy(v: np.ndarray) -> np.ndarray:
        return py1 - ((v - y_min) / (y_max - y_min)) * ph

    idx = np.arange(n, dtype=float)
    xs = sx(idx)
    ys_l = sy(eq_l)
    ys_f = sy(eq_f)
    y_zero = float(sy(np.array([0.0]))[0])

    # Dense vertical + horizontal graph-paper gridlines (intentionally NOT minimal)
    grid_lines: list[str] = []
    for bar in range(0, n + 1, 25):
        x = float(sx(np.array([float(bar)]))[0])
        is_major = (bar % 100 == 0)
        stroke = "#C4C4C4" if is_major else "#EBEBEB"
        sw = "1.0" if is_major else "0.7"
        grid_lines.append(f'<line x1="{x:.1f}" y1="{py0}" x2="{x:.1f}" y2="{py1}" stroke="{stroke}" stroke-width="{sw}"/>')
        if is_major:
            grid_lines.append(
                f'<text x="{x:.1f}" y="{py1 + 20}" text-anchor="middle" font-family="Consolas, Menlo, monospace" '
                f'font-size="12" fill="#000000">{bar}</text>'
            )

    y_ticks = np.arange(y_min, y_max + 1e-6, major_step)
    for yv in np.arange(y_min, y_max + 1e-6, minor_step):
        y = float(sy(np.array([yv]))[0])
        if y < py0 - 0.5 or y > py1 + 0.5:
            continue
        is_major = (abs((yv - y_min) % major_step) < 1e-6)
        stroke = "#C4C4C4" if is_major else "#EBEBEB"
        sw = "1.0" if is_major else "0.7"
        grid_lines.append(f'<line x1="{px0}" y1="{y:.1f}" x2="{px1}" y2="{y:.1f}" stroke="{stroke}" stroke-width="{sw}"/>')
    for yv in y_ticks:
        y = float(sy(np.array([yv]))[0])
        grid_lines.append(
            f'<text x="{px0 - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="Consolas, Menlo, monospace" '
            f'font-size="12" fill="#000000">{yv:+.0f}%</text>'
        )

    # Shaded area between leaky curve and 0%
    poly_l = _polyline(xs, ys_l)
    poly_f = _polyline(xs, ys_f)
    fill_l_pts = f"{xs[0]:.1f},{y_zero:.1f} {poly_l} {xs[-1]:.1f},{y_zero:.1f}"

    # Callout anchor points placed cleanly inside the plot box
    kl = int(n * 0.58)
    kf = int(n * 0.72)
    ax_l, ay_l = float(xs[kl]), float(ys_l[kl])
    ax_f, ay_f = float(xs[kf]), float(ys_f[kf])

    # Keep boxes strictly inside plot box
    l_box_x = max(px0 + 20.0, ax_l - 380.0)
    l_box_y = max(py0 + 18.0, ay_l - 96.0)
    f_box_x = max(px0 + 20.0, ax_f - 360.0)
    f_box_y = min(py1 - 62.0, ay_f - 86.0)

    l_ret = leaky_res["total_return"] * 100.0
    f_ret = fixed_res["total_return"] * 100.0

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <!-- Pure white industrial background -->
  <rect x="0" y="0" width="{w}" height="{h}" fill="#FFFFFF"/>
  <!-- Outer hard black frame -->
  <rect x="12" y="12" width="{w - 24}" height="{h - 24}" fill="none" stroke="#000000" stroke-width="2"/>

  <!-- Hard black top header strip (zero border-radius, brutalist lab sheet) -->
  <rect x="12" y="12" width="{w - 24}" height="46" fill="#000000"/>
  <text x="28" y="42" font-family="Meiryo, Yu Gothic UI, sans-serif" font-size="19" font-weight="700" fill="#FFFFFF">
    エッジゼロの完全ランダムデータでも、リーク1つで「右肩上がり」は作れる
  </text>

  <!-- Hard square status badge on top-right -->
  <rect x="{w - 248}" y="20" width="222" height="30" fill="{COLOR_LEAKY}"/>
  <text x="{w - 137}" y="40" text-anchor="middle" font-family="Consolas, Menlo, monospace" font-size="13" font-weight="700" fill="#000000">
    CHECKER: FAIL (2 BUGS)
  </text>

  <!-- Sub-bar with raw experiment parameters -->
  <rect x="12" y="58" width="{w - 24}" height="32" fill="#F2F2F2" stroke="#000000" stroke-width="1.5"/>
  <text x="28" y="79" font-family="Consolas, Menlo, monospace" font-size="12" fill="#000000">
    DATA: synthetic_random_walk(n=2000, seed=42, true_edge=0.000)  |  SPLIT: 60% train / 40% test ({n} bars)  |  COLORS: {COLOR_LEAKY} / {COLOR_FIXED}
  </text>

  <!-- Dense graph-paper grid -->
  {"".join(grid_lines)}

  <!-- Zero baseline -->
  <line x1="{px0}" y1="{y_zero:.1f}" x2="{px1}" y2="{y_zero:.1f}" stroke="#000000" stroke-width="1.5" stroke-dasharray="6,4"/>

  <!-- Leaky fill + curve -->
  <polygon points="{fill_l_pts}" fill="{COLOR_LEAKY}" fill-opacity="0.18"/>
  <polyline points="{poly_l}" fill="none" stroke="{COLOR_LEAKY}" stroke-width="3.0" stroke-linejoin="miter"/>

  <!-- Fixed causal curve -->
  <polyline points="{poly_f}" fill="none" stroke="{COLOR_FIXED}" stroke-width="2.8" stroke-linejoin="miter"/>

  <!-- Hard 4-sided black box around plot -->
  <rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" fill="none" stroke="#000000" stroke-width="2"/>

  <!-- Axis titles -->
  <text x="{px0 + pw / 2:.1f}" y="{py1 + 42}" text-anchor="middle" font-family="Consolas, Menlo, monospace" font-size="12" fill="#000000">
    TEST BARS (OUT-OF-SAMPLE INDEX)
  </text>
  <text x="26" y="{py0 + ph / 2:.1f}" text-anchor="middle" font-family="Consolas, Menlo, monospace" font-size="12" fill="#000000" transform="rotate(-90 26 {py0 + ph / 2:.1f})">
    CUMULATIVE RETURN (%)
  </text>

  <!-- Blunt rectangular callout: LEAKY -->
  <circle cx="{ax_l:.1f}" cy="{ay_l:.1f}" r="5" fill="{COLOR_LEAKY}" stroke="#000000" stroke-width="1.5"/>
  <polyline points="{ax_l:.1f},{ay_l:.1f} {l_box_x + 318:.1f},{l_box_y + 24:.1f}" fill="none" stroke="#000000" stroke-width="1.5"/>
  <rect x="{l_box_x:.1f}" y="{l_box_y:.1f}" width="318" height="46" fill="#FFFFFF" stroke="#000000" stroke-width="1.8"/>
  <rect x="{l_box_x:.1f}" y="{l_box_y:.1f}" width="8" height="46" fill="{COLOR_LEAKY}"/>
  <text x="{l_box_x + 16:.1f}" y="{l_box_y + 20:.1f}" font-family="Meiryo, Yu Gothic UI, sans-serif" font-size="13" font-weight="700" fill="#000000">
    リーク込み（偽の聖杯）: {l_ret:+.1f}%
  </text>
  <text x="{l_box_x + 16:.1f}" y="{l_box_y + 38:.1f}" font-family="Consolas, Menlo, monospace" font-size="11" fill="#000000">
    Sharpe={leaky_res["sharpe"]:.2f} / center=True + lag ignored
  </text>

  <!-- Blunt rectangular callout: FIXED -->
  <circle cx="{ax_f:.1f}" cy="{ay_f:.1f}" r="5" fill="{COLOR_FIXED}" stroke="#000000" stroke-width="1.5"/>
  <polyline points="{ax_f:.1f},{ay_f:.1f} {f_box_x + 318:.1f},{f_box_y + 24:.1f}" fill="none" stroke="#000000" stroke-width="1.5"/>
  <rect x="{f_box_x:.1f}" y="{f_box_y:.1f}" width="318" height="46" fill="#FFFFFF" stroke="#000000" stroke-width="1.8"/>
  <rect x="{f_box_x:.1f}" y="{f_box_y:.1f}" width="8" height="46" fill="{COLOR_FIXED}"/>
  <text x="{f_box_x + 16:.1f}" y="{f_box_y + 20:.1f}" font-family="Meiryo, Yu Gothic UI, sans-serif" font-size="13" font-weight="700" fill="#000000">
    修正後（本来の期待値ゼロ）: {f_ret:+.1f}%
  </text>
  <text x="{f_box_x + 16:.1f}" y="{f_box_y + 38:.1f}" font-family="Consolas, Menlo, monospace" font-size="11" fill="#000000">
    Sharpe={fixed_res["sharpe"]:.2f} / prefix=PASS, lag=PASS
  </text>

  <!-- Bottom raw readout strip (like a lab printout) -->
  <rect x="28" y="{h - 86}" width="{w - 56}" height="58" fill="#F9F9F9" stroke="#000000" stroke-width="1.5"/>
  <text x="40" y="{h - 62}" font-family="Consolas, Menlo, monospace" font-size="12" font-weight="700" fill="#000000">
    [PREFIX FAIL] {leaky_prefix_summary}
  </text>
  <text x="40" y="{h - 41}" font-family="Consolas, Menlo, monospace" font-size="12" fill="#000000">
    [LAG FAIL]    {leaky_lag_summary}
  </text>
</svg>
'''
    out_path.write_text(svg, encoding="utf-8")
