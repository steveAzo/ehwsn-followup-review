"""Seasonal-class comparison at a common, adequately provisioned design point (as in Ahmed et al. 2019):
100 Wh store (2,000 h of full load for the 50 mW node). Calibration year 2015 (Omega, panel sizing, FHC factor,
history windows); evaluation 2016-2020 run continuously from a full store (2021-2023 are sealed for confirmation).
Panel sizing: the smallest panel with no downtime at a constant 40% duty over the calibration year repeated three
times from a full store (steady state, not the initial reserve). Throughput is also reported adjusted for the net
change in stored energy (duty_adj), so spending the initial reserve earns no credit.
Usage (from Paper6): python -I src/eval/run_seasonal.py SITE > results/seasonal_<SITE>.txt
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bound_lp import solve  # noqa: E402
from pilot import slot_energy  # noqa: E402
from predictors import ewma  # noqa: E402
from seasonal import FHC, LAT, LTENO, clear_sky_daily  # noqa: E402
from sim2 import Kansal, LQTracker, Node2, Reactive, RLMan, run  # noqa: E402


class Const:
    def __init__(self, dc):
        self.dc = dc

    def start(self, d, p):
        pass

    def duty(self, i, soc):
        return self.dc

    def observe(self, i, h):
        pass


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    site = sys.argv[1] if len(sys.argv) > 1 else "BMS"
    E, starts, gaps, _ = slot_energy([2015, 2016, 2017, 2018, 2019, 2020], site)
    doy = np.array([s.dayofyear for s in starts])
    y18 = np.array([s.year == 2015 for s in starts])  # calibration year (name kept from the one-year version)
    y19 = ~y18  # evaluation years 2016-2020
    print(f"days: calibration {y18.sum()}, evaluation {y19.sum()}, gap days {int(gaps.sum())}")
    clear = clear_sky_daily(LAT[site])
    omega = E[y18].sum() / clear[doy[y18]].sum()
    node = Node2(cap_h=2000.0)
    # panel sizing on 2018: smallest scale with no downtime at a constant 40% duty from a full store
    lo, hi = 1e-6, 1.0
    for _ in range(50):
        mid = (lo + hi) / 2
        rep = np.vstack([E[y18]] * 3) * mid
        r = run(node, rep, rep, Const(0.4), soc0=1.0)
        lo, hi = (mid, hi) if r["downtime"] > 0 else (lo, mid)
    scale = hi
    H18, H19 = E[y18] * scale, E[y19] * scale
    ein = clear * omega * scale
    print(f"## {site}: Omega {omega:.3f}; panel scale {scale:.3e}; mean daily harvest (evaluation) = {H19.sum(1).mean() / (node.Pc * 86400):.3f} x full-load day; "
          f"store 2,000 h")
    hist = H18.sum(axis=1)
    d19 = doy[y19]
    # FHC calibration factor on 2018 only: the largest factor in a grid with no downtime on 2018
    cf = 0.5
    for f in np.arange(1.0, 0.49, -0.05):
        m = FHC(node, ein, doy[y18], hist, doy[y18], scale="calib", calib_factor=f)
        if run(node, H18, H18, m, soc0=1.0)["downtime"] == 0:
            cf = round(f, 2)
            break
    print(f"FHC calibration factor chosen on the calibration year (2015): {cf}")
    P = ewma(E) * scale
    managers = {
        "LT-ENO": LTENO(node, ein, d19, hist, doy[y18], design_dc=0.4),
        "FHC plain": FHC(node, ein, d19, hist, doy[y18], scale="none"),
        "FHC fig6 estimate (text)": FHC(node, ein, d19, hist, doy[y18], scale="fig6_estimate"),
        "FHC fig6 use (caption)": FHC(node, ein, d19, hist, doy[y18], scale="fig6_use"),
        "FHC calibrated on 2015": FHC(node, ein, d19, hist, doy[y18], scale="calib", calib_factor=cf),
        "Kansal text, EWMA": Kansal(node, follow_text=True),
        "LQ-Tracker": LQTracker(node),
        "RLMan R3": RLMan(node, clamp="psi"),
        "Reactive": Reactive(node),
        "Constant 40%": Const(0.4),
    }
    bm = solve(Node2(cap_h=2000.0, d_min=0.0), H19.reshape(-1), soc0=1.0)
    bx = solve(Node2(cap_h=2000.0, d_min=0.0), H19.reshape(-1), objective="maxmin", soc0=1.0)
    rows = [dict(manager="Bound (free, mean)", duty_mean=bm["duty_mean"], downtime=0.0, duty_day_min=np.nan),
            dict(manager="Bound (max-min level)", duty_mean=bx["duty_mean"], downtime=0.0, duty_day_min=bx["duty_min"])]
    for name, m in managers.items():
        r = run(node, H19, P[y19], m, soc0=1.0)
        rows.append(dict(manager=name, **r))
    df = pd.DataFrame(rows)
    total_J = node.Pc * H19.size * node.T_s
    df["duty_adj"] = df.duty_mean - (1.0 - df.soc_end.fillna(1.0)) * node.cap_J / total_J
    df["frac_bound"] = df.duty_mean / bm["duty_mean"]
    df.to_csv(f"results/seasonal_{site}.csv", index=False)
    print(df[["manager", "duty_mean", "duty_adj", "frac_bound", "duty_day_min", "downtime", "wasted", "soc_end"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
