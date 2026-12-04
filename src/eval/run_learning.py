"""Learning predictors against the classic ones on one exploration site (train 2018, test 2019).
Usage (from Paper6): python -I src/eval/run_learning.py SITE > results/learning_<SITE>.txt
Outputs: results/learning_<SITE>_onestep.csv, results/learning_<SITE>_kansal.csv
"""
import itertools
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bound_lp import solve  # noqa: E402
from learn_predictors import fit_predict, models  # noqa: E402
from pilot import errors, slot_energy  # noqa: E402
from predictors import PREDICTORS, ewma, persistence_yesterday, pro_energy, wcma  # noqa: E402
from sim2 import Kansal, Node2, run  # noqa: E402


def mean_days(E, D=4):
    P = np.full_like(E, np.nan)
    for d in range(D, len(E)):
        P[d] = E[d - D:d].mean(axis=0)
    return P


def model_size(m):
    m = m.steps[-1][1] if hasattr(m, "steps") else m
    if hasattr(m, "estimators_"):
        return sum(t.tree_.node_count for t in m.estimators_), "tree nodes"
    if hasattr(m, "booster_"):
        return sum(t["num_leaves"] * 2 - 1 for t in m.booster_.dump_model()["tree_info"]), "tree nodes"
    if hasattr(m, "coefs_"):
        return sum(c.size for c in m.coefs_) + sum(b.size for b in m.intercepts_), "weights"
    return None, ""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    site = sys.argv[1] if len(sys.argv) > 1 else "BMS"
    E, starts, gaps, _ = slot_energy([2018, 2019], site)
    doy = np.array([s.dayofyear for s in starts])
    y19 = np.array([s.year == 2019 for s in starts])
    train = ~y19
    test = y19 & ~gaps

    # 1. one-step accuracy
    t0 = time.time()
    P1 = {k: f(E) for k, f in PREDICTORS.items() if k != "oracle"}
    P1["wcma_tuned2018"] = wcma(E, alpha=0.3, D=10, K=1) if site == "BMS" else None
    P1["pro_energy_tuned2018"] = pro_energy(E, alpha=0.3, D=30, K=2) if site == "BMS" else None
    P1 = {k: v for k, v in P1.items() if v is not None}
    L1 = fit_predict(E, doy, train, "onestep")
    P1.update({k + "_learn": v for k, v in L1.items()})
    rows = [dict(predictor=k, **{m: round(v, 4) for m, v in errors(E, P, test).items()}) for k, P in P1.items()]
    df1 = pd.DataFrame(rows).sort_values("nmae")
    df1.to_csv(f"results/learning_{site}_onestep.csv", index=False)
    print(f"## {site}: one-step accuracy on 2019 (learning models trained on 2018 only); {time.time() - t0:.0f}s")
    print(df1.to_string(index=False))

    # 2. day-ahead accuracy
    PD = {"yesterday": persistence_yesterday(E), "ewma": ewma(E), "mean4": mean_days(E)}
    LD = fit_predict(E, doy, train, "dayahead")
    PD.update({k + "_learn": v for k, v in LD.items()})
    rows = [dict(predictor=k, **{m: round(v, 4) for m, v in errors(E, P, test).items()}) for k, P in PD.items()]
    print(f"\n## {site}: day-ahead accuracy on 2019")
    print(pd.DataFrame(rows).sort_values("nmae").to_string(index=False))

    # model sizes (fit once more on the training rows to read the structure)
    print("\n## model size (day-ahead form)")
    from learn_predictors import features_dayahead
    X, idx = features_dayahead(E, doy)
    dd = np.array([i[0] for i in idx])
    yv = np.array([E[i] for i in idx])
    for name, m in models().items():
        m.fit(X[train[dd]], yv[train[dd]] / E.max())
        print(f"{name}: {model_size(m)[0]} {model_size(m)[1]}")

    # 3. Kansal with day-ahead predictors, against the bound
    PD["oracle"] = E.copy()
    rows = []
    for ratio, cap, leak in itertools.product([0.3, 0.6, 1.2], [2, 8, 24, 72], [0.0, 0.01]):
        node = Node2(cap_h=cap, leak_per_h=leak)
        scale = ratio * node.Pc * 86400 / E[y19].sum(axis=1).mean()
        H = E[y19] * scale
        bound = solve(Node2(cap_h=cap, leak_per_h=leak, d_min=0.0), H.reshape(-1))["duty_mean"]
        for mname, follow in (("kansal", False), ("kansal_text", True)):
            for pname, P in PD.items():
                r = run(node, H, np.nan_to_num(P[y19]) * scale, Kansal(node, follow_text=follow))
                rows.append(dict(ratio=ratio, cap_h=cap, leak=leak, manager=mname, predictor=pname, bound=round(bound, 4),
                                 frac_bound=round(r["duty_mean"] / bound, 4), **{k: round(v, 4) for k, v in r.items()}))
    df = pd.DataFrame(rows)
    df.to_csv(f"results/learning_{site}_kansal.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_rows", 500):
        for v in ("frac_bound", "downtime"):
            print(f"\n## {site} 2019, Kansal text reading: {v}")
            print(df[df.manager == "kansal_text"].pivot_table(index=["ratio", "cap_h", "leak"], columns="predictor", values=v).round(3).to_string())


if __name__ == "__main__":
    main()
