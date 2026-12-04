"""Implementation gate for WCMA (Piorno et al. 2009).

The paper reports 9.8% (WCMA) and 28.6% (EWMA) on 45 consecutive days of its own panel data, with
Err = mean |1 - E_real / E_pred| over slots whose real energy is at least 10% of the maximum, and with the
parameters (alpha 0.7, D 4, K 3) chosen on the same 45 days. Here: the same error definition on every
45-day window of 2018-2019 BMS data, (a) with the paper's parameters and (b) with parameters re-tuned
in-sample on each window, as the paper did. Also checks the paper's worked example (Table I).
Usage (from Paper6): python -I src/eval/gate_wcma.py [SITE] > results/gate_wcma_<SITE>.txt
"""
import itertools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pilot import slot_energy  # noqa: E402
from predictors import ewma, wcma  # noqa: E402


def piorno_err(E, P, rows):
    e, p = E[rows], P[rows]
    m = np.isfinite(p) & (e >= 0.1 * E[rows].max()) & (p > 0)
    return float(np.mean(np.abs(1 - e[m] / p[m])))


def table1_check():
    # Rows d-4..d and slots n-2, n-1, n, n+1 from the paper's Table I (mW); D 4, K 3, alpha 0.7
    T = np.array([[277, 272, 221, 263], [350, 353, 347, 347], [345, 346, 349, 353], [249, 255, 314, 289], [342, 256, 230, 0]], float)
    M = T[:4].mean(axis=0)
    v = T[4, :3] / M[:3]
    p = np.arange(1, 4) / 3
    gap = v @ p / p.sum()
    pred = 0.7 * T[4, 2] + (1 - 0.7) * M[3] * gap
    return M.round(0), v.round(2), round(gap, 2), round(pred, 1)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    M, v, gap, pred = table1_check()
    print("Table I check: mean", M, "V", v, "GAP", gap, "prediction", pred, "(paper: mean 305 306 307 313, V 1.12 0.84 0.75, GAP 0.84)")
    site = sys.argv[1] if len(sys.argv) > 1 else "BMS"
    print("site", site)
    E, _, gaps, _ = slot_energy([2018, 2019], site)
    print("gap days", int(gaps.sum()))
    days = len(E)
    Pw, Pe = wcma(E), ewma(E)
    grid = list(itertools.product([0.3, 0.5, 0.7, 0.9], [2, 4, 7, 10], [1, 2, 3, 5]))
    cache = {g: wcma(E, alpha=g[0], D=g[1], K=g[2]) for g in grid}
    res = []
    for start in range(15, days - 45 + 1, 15):  # 45-day windows, stepped by 15 days
        rows = np.zeros(days, bool)
        rows[start:start + 45] = True
        tuned = min(piorno_err(E, cache[g], rows) for g in grid)
        res.append((start, piorno_err(E, Pw, rows), tuned, piorno_err(E, Pe, rows)))
    r = np.array(res)
    q = lambda x: f"median {np.median(x):.3f}, min {x.min():.3f}, max {x.max():.3f}"  # noqa: E731
    print(f"\n45-day windows: {len(r)}")
    print("WCMA, paper parameters:      ", q(r[:, 1]))
    print("WCMA, tuned in-sample:       ", q(r[:, 2]))
    print("EWMA (alpha 0.5):            ", q(r[:, 3]))
    print("Windows with WCMA (tuned) <= 0.10:", int((r[:, 2] <= 0.10).sum()), "; <= 0.12:", int((r[:, 2] <= 0.12).sum()))
    print("\nstart_day  wcma_paper  wcma_tuned  ewma")
    for s, a, b, c in res:
        print(f"{s:9d}  {a:10.3f}  {b:10.3f}  {c:6.3f}")


if __name__ == "__main__":
    main()
