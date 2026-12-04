"""Pilot for Part II: NREL SRRL BMS (Golden, CO), global horizontal irradiance (CMP22), 30-minute slots.

Steps: (1) build slot energies for 2018-2019; (2) score predictors on 2019 with paper defaults and with parameters
tuned on 2018 only; (3) run each predictor through the reactive and predictive managers for several storage sizes
and harvest levels. Gate: WCMA error should be near the value its paper reports for NREL data (about 10%).
Usage (from Paper6): python -I src/eval/pilot.py > results/pilot.txt
"""
import itertools
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from node_sim import MANAGERS, Node, simulate  # noqa: E402
from predictors import PREDICTORS, pro_energy, wcma  # noqa: E402

COL = "Global CMP22 (vent/cor) [W/m^2]"
N = 48  # slots per day


GHI_COLS = [COL, "Global CMP22 [W/m^2]", "Global Horiz [W/m^2]", "Global Horizontal [W/m^2]", "Global Horiz (platform) [W/m^2]"]  # reference pyranometer column, by station


def slot_energy(years, site="BMS"):
    df = pd.concat([pd.read_parquet(f"data/midc/{site}_{y}.parquet") for y in years])
    col = next(c for c in GHI_COLS if c in df.columns)
    s = df.set_index("time")[col].clip(lower=0)
    s = s.resample("1min").mean().interpolate(limit=30)
    days = s.resample("D").count()
    slots = s.resample("30min").mean() * 1800  # J per m^2 per slot
    E = slots.to_numpy()
    nd = len(E) // N
    E = E[:nd * N].reshape(nd, N)
    gaps = np.isnan(E).any(axis=1)
    E = np.where(np.isnan(E), 0.0, E)
    return E, slots.index[:nd * N:N], gaps, days


def errors(E, P, rows):
    e, p = E[rows], P[rows]
    ok = np.isfinite(p)
    out = {}
    for name, thr in (("mape_1pct", 0.01), ("mape_10pct", 0.10)):
        m = ok & (e > thr * E.max())
        out[name] = float(np.mean(np.abs(p[m] - e[m]) / e[m]))
    m = ok & (e > 0.01 * E.max())
    out["nmae"] = float(np.abs(p[m] - e[m]).sum() / e[m].sum())
    out["nrmse"] = float(np.sqrt(np.mean((p[m] - e[m]) ** 2)) / e[m].mean())
    return out


def main():
    E, starts, gaps, _ = slot_energy([2018, 2019])
    y2019 = np.array([s.year == 2019 for s in starts])
    tune = ~y2019 & ~gaps
    test = y2019 & ~gaps
    tune[:15] = False  # warm-up history
    print(f"days: {len(E)}; tuning days (2018) {tune.sum()}; test days (2019) {test.sum()}; days with gaps {gaps.sum()}")

    print("\n## Predictor error on 2019, paper defaults")
    preds = {}
    for name, fn in PREDICTORS.items():
        preds[name] = fn(E)
        print(f"{name:12s}", {k: round(v, 3) for k, v in errors(E, preds[name], test).items()})

    print("\n## Tuned on 2018 (criterion nmae), scored on 2019")
    grid = {"wcma": (wcma, dict(alpha=[0.3, 0.5, 0.7, 0.9], D=[2, 4, 7, 10], K=[1, 2, 3, 5])),
            "pro_energy": (pro_energy, dict(alpha=[0.3, 0.5, 0.7, 0.9], D=[10, 20, 30], K=[2, 4, 6]))}
    for name, (fn, g) in grid.items():
        best = None
        for vals in itertools.product(*g.values()):
            kw = dict(zip(g.keys(), vals))
            sc = errors(E, fn(E, **kw), tune)["nmae"]
            if best is None or sc < best[0]:
                best = (sc, kw)
        preds[name + "_tuned"] = fn(E, **best[1])
        print(f"{name:12s} best {best[1]} tune-nmae {best[0]:.3f} ->", {k: round(v, 3) for k, v in errors(E, preds[name + '_tuned'], test).items()})

    print("\n## Managers on 2019 (h scaled so mean daily harvest = ratio x daily full-load demand)")
    rows = []
    t0 = int(np.argmax(y2019)) * N
    for ratio, cap, leak in itertools.product([0.3, 0.6, 1.2], [2, 8, 24, 72], [0.0, 0.01]):
        node = Node(cap_h=cap, leak_per_h=leak)
        full_day = node.P_active * 24 * 3600
        scale = ratio * full_day / E[y2019].sum(axis=1).mean()
        h = (E.reshape(-1) * scale)[t0:]
        for pname, P in preds.items():
            for mname, mfn in MANAGERS.items():
                if mname == "reactive" and pname != "oracle":
                    continue  # reactive ignores predictions; run once
                r = simulate(node, h, (P.reshape(-1) * scale)[t0:], mfn)
                rows.append(dict(ratio=ratio, cap_h=cap, leak=leak, predictor=pname if mname != "reactive" else "-",
                                 manager=mname, **{k: round(v, 4) for k, v in r.items()}))
    df = pd.DataFrame(rows)
    os.makedirs("results", exist_ok=True)
    df.to_csv("results/pilot_managers.csv", index=False)
    with pd.option_context("display.width", 200, "display.max_rows", 500):
        piv = df.pivot_table(index=["ratio", "cap_h", "leak"], columns=["manager", "predictor"], values="downtime")
        print("\nDowntime share (lower is better)")
        print(piv.round(3).to_string())
        piv = df.pivot_table(index=["ratio", "cap_h", "leak"], columns=["manager", "predictor"], values="duty_mean")
        print("\nMean duty cycle when up (higher is better)")
        print(piv.round(3).to_string())


if __name__ == "__main__":
    main()
