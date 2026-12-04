"""Post-hoc sensitivity and robustness analyses for Part II (revision 1, 2026-12-04).

Not part of the frozen confirmation. The frozen modules are imported unchanged; nothing in results/confirm* is
overwritten. Every output goes to results/sens/<analysis>/. Registered verdicts stand as reported; these analyses ask
whether the registered findings survive changes the reviewers asked about.

Analyses (run one at a time; the PC has 3.7 GB of RAM):
  year2023 SITE          the frozen diurnal tests (confirm.diurnal) with tuning/training on 2022 and testing on 2023
  node VARIANT SITE      the registered diurnal grid (24 settings, same predictors) under a node variant (VARIANTS)
  node VARIANT KIND NAME the same for an indoor or thermal trace (KIND = indoor | thermal), split as registered
  fine SITE | fine KIND NAME
                         storage 1-168 h x leakage 0-2%/h x ratio 0.3/0.6/1.2, managers Kansal (both readings, EWMA),
                         reactive, LQ-Tracker, RLMan R3, with the free bound; keeps daily duty cycles for the bootstrap
  slots MIN SITE         the registered grid with classic predictors on MIN-minute slots (15 or 60) instead of 30
Node variant 'base' reproduces the registered grid; src/eval/sens_report.py checks that it does, exactly.
Usage (from Paper6): python -I -W ignore src/eval/sensitivity.py node base BMS
"""
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.optimize import linprog

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import confirm  # noqa: E402
from confirm import mean_days  # noqa: E402
from confirm_other import load as load_other  # noqa: E402
from learn_predictors import fit_predict  # noqa: E402
from pilot import GHI_COLS, slot_energy  # noqa: E402
from predictors import ewma, persistence_yesterday  # noqa: E402
from sim2 import Kansal, LQTracker, Node2, Reactive, RLMan  # noqa: E402

# Node variants. eta: storage efficiency (Kansal's eta, registered 0.8). conv_q: quiescent loss of a harvesting
# converter as a fraction of the active load power Pc; output power = max(0.9 * P_in - q * Pc, 0) (a buck-boost
# converter with 90% peak efficiency and a fixed overhead; efficiency falls at low input power). sleep: power drawn
# in every slot whether active or not, as a fraction of Pc (registered: 0, as in Kansal et al.).
VARIANTS = {
    "base": dict(eta=0.8, conv_q=None, sleep=0.0),
    "eta06": dict(eta=0.6, conv_q=None, sleep=0.0),
    "eta095": dict(eta=0.95, conv_q=None, sleep=0.0),
    "conv1": dict(eta=0.8, conv_q=0.01, sleep=0.0),
    "conv5": dict(eta=0.8, conv_q=0.05, sleep=0.0),
    "sleep01": dict(eta=0.8, conv_q=None, sleep=0.001),
    "sleep1": dict(eta=0.8, conv_q=None, sleep=0.01),
    "combined": dict(eta=0.7, conv_q=0.01, sleep=0.001),
}
GRID = list(itertools.product([0.3, 0.6, 1.2], [2, 8, 24, 72], [0.0, 0.01]))
FINE = list(itertools.product([0.3, 0.6, 1.2], [1, 2, 4, 8, 16, 24, 48, 72, 168], [0.0, 0.001, 0.005, 0.01, 0.02]))


def converter(H, node, q):
    """Converter output energy per slot for harvest energy per slot H (node units)."""
    if q is None:
        return H
    P = H / node.T_s
    return np.maximum(0.9 * P - q * node.Pc, 0.0) * node.T_s


def run_ext(node, H, pred_day, manager, soc0=0.5, sleep=0.0):
    """sim2.run with an optional constant sleep draw (fraction of Pc, supplied from harvest first, then from the store).
    With sleep = 0 it performs the same operations as sim2.run (checked by the 'base' variant). Also returns daily duty."""
    days, N = H.shape
    B = soc0 * node.cap_J
    leak = (1 - node.leak_per_h) ** (node.T_s / 3600)
    down = wasted = 0
    duties = np.zeros((days, N))
    PcT = node.full_slot_J
    s = sleep * node.Pc * node.T_s
    for d in range(days):
        manager.start(d, pred_day[d])
        for i in range(N):
            D = float(np.clip(manager.duty(i, B / node.cap_J), node.d_min, node.d_max))
            h0 = H[d, i]
            c = max(s - h0, 0.0)  # sleep energy the store must supply
            h = max(h0 - s, 0.0)  # harvest left after the sleep draw
            draw = D * max(PcT - h, 0.0) + c
            store = node.eta * (h * (1 - D) + D * max(h - PcT, 0.0))
            if B + store >= draw - 1e-6:
                B = B - draw + store
                duties[d, i] = D
            else:
                B += node.eta * h
                down += 1
            if B > node.cap_J:
                wasted += (B - node.cap_J) / node.eta
                B = node.cap_J
            B *= leak
            manager.observe(i, h0)
    n = days * N
    up = duties[duties > 0]
    return {"downtime": down / n, "duty_mean": float(duties.mean()), "duty_up_mean": float(up.mean()) if len(up) else 0.0,
            "duty_p5": float(np.percentile(duties, 5)), "duty_day_min": float(duties.mean(axis=1).min()),
            "wasted": wasted / max(H.sum(), 1e-12), "soc_end": B / node.cap_J}, duties.mean(axis=1)


def bound_ext(node, h, soc0=0.5, sleep=0.0, d_lo=0.0):
    """bound_lp.solve (objective 'mean') with the sleep draw of run_ext as a constant term. Same LP when sleep = 0."""
    n = len(h)
    PcT, eta = node.full_slot_J, node.eta
    L = (1 - node.leak_per_h) ** (node.T_s / 3600)
    s = sleep * node.Pc * node.T_s
    c = np.maximum(s - h, 0.0)
    h = np.maximum(h - s, 0.0)
    a = eta * h - c
    k = np.where(h < PcT, -(PcT - h) - eta * h, eta * (h - PcT) - eta * h)
    iD, iB = np.arange(n), n + np.arange(n)
    rows = np.r_[np.arange(n), np.arange(n), np.arange(1, n)]
    cols = np.r_[iB, iD, iB[:-1]]
    vals = np.r_[np.ones(n), -L * k, np.full(n - 1, -L)]
    A = sp.csr_matrix((vals, (rows, cols)), shape=(n, 2 * n))
    b_ub = L * a
    b_ub[0] += L * soc0 * node.cap_J
    bounds = [(d_lo, node.d_max)] * n + [(0.0, L * node.cap_J)] * n
    cc = np.zeros(2 * n)
    cc[iD] = -1.0
    r = linprog(cc, A_ub=A, b_ub=b_ub, bounds=bounds, method="highs")
    return float(r.x[iD].mean()) if r.status == 0 else np.nan


def cached(key, build):
    """Day-ahead predictions are the same for every node variant; fit them once per trace."""
    f = f"results/sens/cache/{key}.npz"
    if os.path.exists(f):
        z = np.load(f)
        return z["E"], {k[3:]: z[k] for k in z.files if k.startswith("PD_")}, z["ev"]
    E, PD, ev = build()
    os.makedirs(os.path.dirname(f), exist_ok=True)
    np.savez_compressed(f, E=E, ev=ev, **{"PD_" + k: v for k, v in PD.items()})
    return E, PD, ev


def outdoor_inputs(site, YT=2021, YS=2022):
    """Harvest and day-ahead predictions exactly as confirm.diurnal builds them."""
    E, starts, gaps, _ = slot_energy([YT, YS], site)
    yr = np.array([s.year for s in starts])
    doy = np.array([s.dayofyear for s in starts])
    train = yr == YT
    PD = {"ewma": ewma(E), "mean4": mean_days(E), "yesterday": persistence_yesterday(E)}
    PD.update({k + "_learn": v for k, v in fit_predict(E, doy, train, "dayahead").items()})
    PD["oracle"] = E.copy()
    return E, PD, yr == YS


def other_inputs(kind, name):
    """Harvest and day-ahead predictions exactly as confirm_other builds them (registered split)."""
    E, starts, gaps = load_other(kind, name)
    nd = len(E)
    cut = 365 if nd >= 400 else nd // 2
    train = np.arange(nd) < cut
    doy = np.array([s.dayofyear for s in starts])
    PD = {"ewma": ewma(E), "mean4": mean_days(E), "yesterday": persistence_yesterday(E)}
    PD.update({k + "_learn": v for k, v in fit_predict(E, doy, train, "dayahead").items()})
    return E, PD, ~train


def grid_runs(E, PD, ev, settings, variant, managers, outdoor, keep_daily=False):
    v = VARIANTS[variant]
    res, daily = [], {}
    for ratio, cap, leak in settings:
        node = Node2(cap_h=cap, leak_per_h=leak, eta=v["eta"])
        scale = ratio * node.Pc * 86400 / max(E[ev].sum(axis=1).mean(), 1e-12)
        H = converter(E[ev] * scale, node, v["conv_q"])
        bnode = Node2(cap_h=cap, leak_per_h=leak, d_min=0.0, eta=v["eta"])
        base = dict(ratio=ratio, cap_h=cap, leak=leak, bound_free=bound_ext(bnode, H.reshape(-1), sleep=v["sleep"]))
        if outdoor:
            base["bound_guar"] = bound_ext(bnode, H.reshape(-1), sleep=v["sleep"], d_lo=0.01)
        for mname, M, pname in managers:
            if mname.startswith("kansal"):
                pred = converter(np.nan_to_num(PD[pname][ev]) * scale, node, v["conv_q"])
                m = Kansal(node, follow_text=(mname == "kansal_text"))
            else:
                pred, m = H, M(node)
            r, dd = run_ext(node, H, pred, m, sleep=v["sleep"])
            res.append(dict(base, manager=mname, predictor=pname, **r))
            if keep_daily:
                daily[f"{ratio}|{cap}|{leak}|{mname}|{pname}"] = dd.tolist()
    return res, daily


def reg_managers(PD, outdoor):
    ms = [(m, None, p) for m in ("kansal", "kansal_text") for p in PD]
    ms += [("reactive", Reactive, "-"), ("lqtracker", LQTracker, "-")]
    if outdoor:
        ms.append(("rlman", lambda n: RLMan(n, clamp="psi"), "-"))
    return ms


FINE_MANAGERS = [("kansal", None, "ewma"), ("kansal_text", None, "ewma"), ("reactive", Reactive, "-"),
                 ("lqtracker", LQTracker, "-"), ("rlman", lambda n: RLMan(n, clamp="psi"), "-")]


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(obj, open(path, "w"), default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o), indent=1)
    print("written", path, flush=True)


def slot_energy_n(years, site, minutes):
    """pilot.slot_energy with slots of the given length."""
    N = 1440 // minutes
    df = pd.concat([pd.read_parquet(f"data/midc/{site}_{y}.parquet") for y in years])
    col = next(c for c in GHI_COLS if c in df.columns)
    s = df.set_index("time")[col].clip(lower=0).resample("1min").mean().interpolate(limit=30)
    slots = s.resample(f"{minutes}min").mean() * minutes * 60
    E = slots.to_numpy()
    nd = len(E) // N
    E = E[:nd * N].reshape(nd, N)
    return np.where(np.isnan(E), 0.0, E), slots.index[:nd * N:N]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    what = a[0]
    if what == "year2023":
        site = a[1]
        out = {"site": site, "dry_run": False, "analysis": "test year 2023 (tune/train 2022)",
               "completeness": {y: confirm.year_ok(site, y) for y in (2022, 2023)}}
        confirm.diurnal(site, out, 2022, 2023)
        dump(f"results/sens/year2023/{site}.json", out)
    elif what == "node":
        variant = a[1]
        if a[2] in ("indoor", "thermal"):
            kind, name = a[2], a[3]
            E, PD, ev = cached(f"{kind}_{name}", lambda: other_inputs(kind, name))
            res, daily = grid_runs(E, PD, ev, GRID, variant, reg_managers(PD, False), False, keep_daily=(variant == "base"))
            reg = json.load(open(f"results/confirm_other/{kind}_{name}.json"))
            out = {k: reg[k] for k in ("kind", "name", "days", "gap_share", "split", "H1", "dayahead_nmae")}
            out.update(variant=variant, node=VARIANTS[variant], grid=res, copied="H1 and dayahead_nmae copied from results/confirm_other (independent of the node)")
            dump(f"results/sens/node_{variant}/other/{kind}_{name}.json", out)
            if daily:
                dump(f"results/sens/daily/{kind}_{name}.json", daily)
        else:
            site = a[2]
            E, PD, ev = cached(site, lambda: outdoor_inputs(site))
            res, daily = grid_runs(E, PD, ev, GRID, variant, reg_managers(PD, True), True, keep_daily=(variant == "base"))
            reg = json.load(open(f"results/confirm/{site}.json"))
            out = {k: reg[k] for k in ("site", "dry_run", "completeness", "H1", "H1_tuned_params", "H6", "dayahead_nmae", "H12", "seasonal") if k in reg}
            out.update(variant=variant, node=VARIANTS[variant], grid=res, copied="H1, H6, H12, seasonal copied from results/confirm (not re-run)")
            dump(f"results/sens/node_{variant}/{site}.json", out)
            if daily:
                dump(f"results/sens/daily/{site}.json", daily)
    elif what == "fine":
        if a[1] in ("indoor", "thermal"):
            kind, name = a[1], a[2]
            E, starts, gaps = load_other(kind, name)
            nd = len(E)
            ev = np.arange(nd) >= (365 if nd >= 400 else nd // 2)
            key = f"{kind}_{name}"
        else:
            key = a[1]
            E, starts, gaps, _ = slot_energy([2021, 2022], key)
            ev = np.array([s.year == 2022 for s in starts])
        PD = {"ewma": ewma(E)}
        res, daily = grid_runs(E, PD, ev, FINE, "base", FINE_MANAGERS, False, keep_daily=False)
        dump(f"results/sens/fine/{key}.json", {"trace": key, "grid": res})
    elif what == "slots":
        minutes, site = int(a[1]), a[2]
        E, starts = slot_energy_n([2021, 2022], site, minutes)
        ev = np.array([s.year == 2022 for s in starts])
        PD = {"ewma": ewma(E), "mean4": mean_days(E), "yesterday": persistence_yesterday(E), "oracle": E.copy()}
        res = []
        for ratio, cap, leak in GRID:
            node = Node2(cap_h=cap, leak_per_h=leak, T_s=minutes * 60.0)
            scale = ratio * node.Pc * 86400 / E[ev].sum(axis=1).mean()
            H = E[ev] * scale
            bnode = Node2(cap_h=cap, leak_per_h=leak, d_min=0.0, T_s=minutes * 60.0)
            base = dict(ratio=ratio, cap_h=cap, leak=leak, bound_free=bound_ext(bnode, H.reshape(-1)), bound_guar=bound_ext(bnode, H.reshape(-1), d_lo=0.01))
            for mname in ("kansal", "kansal_text"):
                for pname, Pd in PD.items():
                    r, _ = run_ext(node, H, np.nan_to_num(Pd[ev]) * scale, Kansal(node, follow_text=(mname == "kansal_text")))
                    res.append(dict(base, manager=mname, predictor=pname, **r))
            for mname, M in (("reactive", Reactive), ("lqtracker", LQTracker), ("rlman", lambda n: RLMan(n, clamp="psi"))):
                r, _ = run_ext(node, H, H, M(node))
                res.append(dict(base, manager=mname, predictor="-", **r))
        dump(f"results/sens/slots{minutes}/{site}.json", {"site": site, "minutes": minutes, "grid": res})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
