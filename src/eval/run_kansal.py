"""Kansal 2007 manager (faithful, two readings of Algorithm 1) against the reactive baseline, with day-ahead predictors.
Usage (from Paper6): python -I src/eval/run_kansal.py SITE > results/kansal_<SITE>.txt
"""
import itertools
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pilot import slot_energy  # noqa: E402
from predictors import ewma, persistence_yesterday  # noqa: E402
from sim2 import MANAGERS2, Node2, run  # noqa: E402
from bound_lp import solve  # noqa: E402


def mean_days(E, D=4):
    P = np.full_like(E, np.nan)
    for d in range(D, len(E)):
        P[d] = E[d - D:d].mean(axis=0)
    return P


DAY_AHEAD = {"yesterday": persistence_yesterday, "ewma": ewma, "mean4": mean_days, "oracle": lambda E: E.copy()}


def main():
    site = sys.argv[1] if len(sys.argv) > 1 else "BMS"
    E, starts, gaps, _ = slot_energy([2018, 2019], site)
    y19 = np.array([s.year == 2019 for s in starts])
    preds = {k: f(E) for k, f in DAY_AHEAD.items()}
    rows = []
    for ratio, cap, leak in itertools.product([0.3, 0.6, 1.2], [2, 8, 24, 72], [0.0, 0.01]):
        node = Node2(cap_h=cap, leak_per_h=leak)
        scale = ratio * node.Pc * 86400 / E[y19].sum(axis=1).mean()
        H = E[y19] * scale
        bound = solve(Node2(cap_h=cap, leak_per_h=leak, d_min=0.0), H.reshape(-1))["duty_mean"]
        rows.append(dict(ratio=ratio, cap_h=cap, leak=leak, manager="bound", predictor="clairvoyant", duty_mean=round(bound, 4), downtime=0.0))
        for mname, M in MANAGERS2.items():
            for pname, P in (preds.items() if mname.startswith("kansal") else [("-", preds["oracle"])]):
                r = run(node, H, P[y19] * scale, M(node))
                rows.append(dict(ratio=ratio, cap_h=cap, leak=leak, manager=mname, predictor=pname, frac_bound=round(r["duty_mean"] / bound, 4),
                                 **{k: round(v, 4) for k, v in r.items()}))
    df = pd.DataFrame(rows)
    os.makedirs("results", exist_ok=True)
    df.to_csv(f"results/kansal_{site}.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_rows", 500):
        for v in ("downtime", "duty_mean", "frac_bound", "wasted"):
            print(f"\n## {site} 2019: {v}")
            print(df.pivot_table(index=["ratio", "cap_h", "leak"], columns=["manager", "predictor"], values=v).round(3).to_string())


if __name__ == "__main__":
    main()
