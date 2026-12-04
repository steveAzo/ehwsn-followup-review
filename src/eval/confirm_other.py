"""Confirmation runs on indoor (data/indoor/*.parquet, column power_w) and thermal (data/thermal/*.parquet, column
power_uw) traces, under hypotheses/H_PART2.md and hypotheses/DEVIATIONS.md (split and completeness rules).
Runs the tests whose wording covers these traces: H1, H4 (leakage part), H5, H7, H8 (indoor), H10.
Writes results/confirm_other/<kind>_<name>.json. A code check on exploration data: --dry-run-exploration runs the same
path on the BMS 2019 outdoor trace loaded as a generic 1-minute series (no confirmation data touched).
Usage (from Paper6): python -I -W ignore src/eval/confirm_other.py indoor|thermal NAME
"""
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bound_lp import solve  # noqa: E402
from learn_predictors import fit_predict  # noqa: E402
from pilot import errors  # noqa: E402
from predictors import ewma, persistence_last, persistence_yesterday, pro_energy, wcma  # noqa: E402
from sim2 import Kansal, LQTracker, Node2, Reactive, run  # noqa: E402
from confirm import mean_days, tune  # noqa: E402


def load(kind, name):
    if kind == "dry":
        df = pd.read_parquet("data/midc/BMS_2019.parquet")
        s = df.set_index("time")["Global CMP22 (vent/cor) [W/m^2]"].clip(lower=0)
    else:
        df = pd.read_parquet(f"data/{kind}/{name}.parquet")
        col = "power_w" if "power_w" in df.columns else "power_uw"
        s = df.set_index("time")[col].clip(lower=0)
    s = s.resample("1min").mean()
    first = s.index[0].normalize() + pd.Timedelta(days=1)  # whole days only
    s = s[first:]
    nd = len(s) // 1440
    s = s.iloc[:nd * 1440]
    si = s.interpolate(limit=30, limit_area="inside")
    slots = si.resample("30min").mean() * 1800
    E = slots.to_numpy().reshape(nd, 48)
    gaps = np.isnan(E).any(axis=1)
    E = np.where(np.isnan(E), 0.0, E)
    starts = slots.index[::48]
    return E, starts, gaps


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    dry = "--dry-run-exploration" in sys.argv
    kind, name = ("dry", "BMS2019") if dry else (sys.argv[1], sys.argv[2])
    E, starts, gaps = load(kind, name)
    nd = len(E)
    out = {"kind": kind, "name": name, "days": nd, "gap_share": float(gaps.mean())}
    if gaps.mean() > 0.10 or nd < 20:
        out["skipped"] = "completeness rule" if gaps.mean() > 0.10 else "too short"
    else:
        cut = 365 if nd >= 400 else nd // 2
        train = np.arange(nd) < cut
        test = ~train & ~gaps
        rows_tune = train & ~gaps
        rows_tune[:min(15, cut // 3)] = False
        out["split"] = {"train_days": int(cut), "test_days": int(nd - cut)}
        doy = np.array([s.dayofyear for s in starts])
        P = {"last": persistence_last(E), "yesterday": persistence_yesterday(E), "ewma": ewma(E), "wcma": wcma(E), "pro_energy": pro_energy(E)}
        Dmax = max(2, min(10, cut // 3))
        P["wcma_tuned"] = wcma(E, **tune(wcma, E, rows_tune, dict(alpha=[0.3, 0.5, 0.7, 0.9], D=[d for d in [2, 4, 7, 10] if d <= Dmax], K=[1, 2, 3, 5])))
        P["pro_energy_tuned"] = pro_energy(E, **tune(pro_energy, E, rows_tune, dict(alpha=[0.3, 0.5, 0.7, 0.9], D=[d for d in [10, 20, 30] if d < cut] or [5], K=[2, 4, 6])))
        P.update({k + "_learn": v for k, v in fit_predict(E, doy, train, "onestep").items()})
        out["H1"] = {k: errors(E, v, test) for k, v in P.items()}
        PD = {"ewma": ewma(E), "mean4": mean_days(E), "yesterday": persistence_yesterday(E)}
        PD.update({k + "_learn": v for k, v in fit_predict(E, doy, train, "dayahead").items()})
        out["dayahead_nmae"] = {k: errors(E, v, test)["nmae"] for k, v in PD.items()}
        ev = ~train
        res = []
        for ratio, cap, leak in itertools.product([0.3, 0.6, 1.2], [2, 8, 24, 72], [0.0, 0.01]):
            node = Node2(cap_h=cap, leak_per_h=leak)
            scale = ratio * node.Pc * 86400 / max(E[ev].sum(axis=1).mean(), 1e-12)
            H = E[ev] * scale
            bfree = solve(Node2(cap_h=cap, leak_per_h=leak, d_min=0.0), H.reshape(-1))["duty_mean"]
            base = dict(ratio=ratio, cap_h=cap, leak=leak, bound_free=bfree)
            for mname, follow in (("kansal", False), ("kansal_text", True)):
                for pname, Pd in PD.items():
                    r = run(node, H, np.nan_to_num(Pd[ev]) * scale, Kansal(node, follow_text=follow))
                    res.append(dict(base, manager=mname, predictor=pname, **r))
            for mname, M in (("reactive", Reactive), ("lqtracker", LQTracker)):
                r = run(node, H, H, M(node))
                res.append(dict(base, manager=mname, predictor="-", **r))
        out["grid"] = res
    od = "results/confirm_dryrun_other" if dry else "results/confirm_other"
    os.makedirs(od, exist_ok=True)
    json.dump(out, open(f"{od}/{kind}_{name}.json", "w"), default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o), indent=1)
    print("written", kind, name, out.get("split", out.get("skipped")))


if __name__ == "__main__":
    main()
