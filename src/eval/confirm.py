"""Confirmation runs for the frozen hypotheses (hypotheses/H_PART2.md). Outdoor traces.

Per station: completeness check (a station-year passes if at most 10% of days have a gap longer than 30 minutes after
interpolation); diurnal tests on tune/train 2021, test 2022 (H1-H7, H9-H12); WCMA reproduction windows within
2021-2022 (H6); seasonal tests on calibration 2020, evaluation 2021-2023 (H13-H16).
Writes results/confirm/<SITE>.json with every measured quantity; summarise with src/eval/confirm_verdicts.py.
Usage (from Paper6): python -I -W ignore src/eval/confirm.py SITE
"""
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bound_lp import solve  # noqa: E402
from gate_wcma import piorno_err  # noqa: E402
from learn_predictors import fit_predict  # noqa: E402
from pilot import errors, slot_energy  # noqa: E402
from predictors import ewma, persistence_last, persistence_yesterday, pro_energy, wcma  # noqa: E402
from seasonal import FHC, LTENO, clear_sky_daily  # noqa: E402
from sim2 import Kansal, LQTracker, Node2, Reactive, RLMan, run  # noqa: E402

LAT = {"BMS": 39.742, "UNLV": 36.107, "UOSMRL": 44.047, "ULL": 30.206, "UAT": 32.230, "NELHA": 19.728}


def mean_days(E, D=4):
    P = np.full_like(E, np.nan)
    for d in range(D, len(E)):
        P[d] = E[d - D:d].mean(axis=0)
    return P


def year_ok(site, y):
    try:
        E, starts, gaps, _ = slot_energy([y], site)
    except Exception as e:  # noqa: BLE001
        return False, f"missing ({e.__class__.__name__})"
    share = float(gaps.mean())
    return share <= 0.10, f"gap days {share:.3f}"


def tune(fn, E, rows, grid):
    best = None
    for vals in itertools.product(*grid.values()):
        kw = dict(zip(grid, vals))
        sc = errors(E, fn(E, **kw), rows)["nmae"]
        if best is None or sc < best[0]:
            best = (sc, kw)
    return best[1]


class Const:
    def __init__(self, dc):
        self.dc = dc

    def start(self, d, p):
        pass

    def duty(self, i, soc):
        return self.dc

    def observe(self, i, h):
        pass


def diurnal(site, out, YT=2021, YS=2022):
    E, starts, gaps, _ = slot_energy([YT, YS], site)
    yr = np.array([s.year for s in starts])
    doy = np.array([s.dayofyear for s in starts])
    train, test = yr == YT, (yr == YS) & ~gaps
    rows_tune = train & ~gaps
    rows_tune[:15] = False
    # H1: one-step accuracy
    P = {"last": persistence_last(E), "yesterday": persistence_yesterday(E), "ewma": ewma(E), "wcma": wcma(E), "pro_energy": pro_energy(E)}
    kw_w = tune(wcma, E, rows_tune, dict(alpha=[0.3, 0.5, 0.7, 0.9], D=[2, 4, 7, 10], K=[1, 2, 3, 5]))
    kw_p = tune(pro_energy, E, rows_tune, dict(alpha=[0.3, 0.5, 0.7, 0.9], D=[10, 20, 30], K=[2, 4, 6]))
    P["wcma_tuned"], P["pro_energy_tuned"] = wcma(E, **kw_w), pro_energy(E, **kw_p)
    P.update({k + "_learn": v for k, v in fit_predict(E, doy, train, "onestep").items()})
    out["H1"] = {k: errors(E, v, test) for k, v in P.items()}
    out["H1_tuned_params"] = {"wcma": kw_w, "pro_energy": kw_p}
    # H6: WCMA, Piorno definition, paper parameters, 45-day windows inside 2021-2022
    days = len(E)
    med = [piorno_err(E, P["wcma"], np.isin(np.arange(days), np.arange(s, s + 45))) for s in range(15, days - 45 + 1, 15)]
    out["H6"] = {"median": float(np.median(med)), "min": float(np.min(med)), "max": float(np.max(med)), "windows": len(med)}
    # day-ahead predictors for the Kansal manager
    PD = {"ewma": ewma(E), "mean4": mean_days(E), "yesterday": persistence_yesterday(E)}
    PD.update({k + "_learn": v for k, v in fit_predict(E, doy, train, "dayahead").items()})
    out["dayahead_nmae"] = {k: errors(E, v, test)["nmae"] for k, v in PD.items()}
    PD["oracle"] = E.copy()
    y2 = yr == YS
    res = []
    for ratio, cap, leak in itertools.product([0.3, 0.6, 1.2], [2, 8, 24, 72], [0.0, 0.01]):
        node = Node2(cap_h=cap, leak_per_h=leak)
        scale = ratio * node.Pc * 86400 / E[y2].sum(axis=1).mean()
        H = E[y2] * scale
        bfree = solve(Node2(cap_h=cap, leak_per_h=leak, d_min=0.0), H.reshape(-1))["duty_mean"]
        bguar = solve(Node2(cap_h=cap, leak_per_h=leak, d_min=0.0), H.reshape(-1), d_lo=0.01)
        base = dict(ratio=ratio, cap_h=cap, leak=leak, bound_free=bfree, bound_guar=bguar["duty_mean"] if bguar["status"] == "ok" else np.nan)
        for mname, follow in (("kansal", False), ("kansal_text", True)):
            for pname, Pd in PD.items():
                r = run(node, H, np.nan_to_num(Pd[y2]) * scale, Kansal(node, follow_text=follow))
                res.append(dict(base, manager=mname, predictor=pname, **r))
        for mname, M in (("reactive", Reactive), ("lqtracker", LQTracker), ("rlman", lambda n: RLMan(n, clamp="psi"))):
            r = run(node, H, H, M(node))
            res.append(dict(base, manager=mname, predictor="-", **r))
    out["grid"] = res
    # H12: RLMan at the paper's 60 s step, ratio 0.6, three readings, 2 h and 24 h
    df = pd.read_parquet(f"data/midc/{site}_{YS}.parquet")
    from pilot import GHI_COLS
    col = next(c for c in GHI_COLS if c in df.columns)
    s = df.set_index("time")[col].clip(lower=0).resample("1min").mean().interpolate(limit=30).fillna(0)
    nd = len(s) // 1440
    E1 = s.to_numpy()[:nd * 1440].reshape(nd, 1440) * 60
    h12 = {}
    for cap in (2, 24):
        node = Node2(cap_h=cap, T_s=60.0)
        H = E1 * 0.6 * node.Pc * 86400 / E1.sum(1).mean()
        for c in ("mean", "update", "psi"):
            r = run(node, H, H, RLMan(node, clamp=c))
            h12[f"{cap}h_{c}"] = r["downtime"]
    out["H12"] = h12


def seasonal(site, out, YC=2020, YE=(2021, 2022, 2023)):
    E, starts, gaps, _ = slot_energy([YC, *YE], site)
    doy = np.array([s.dayofyear for s in starts])
    cal = np.array([s.year == YC for s in starts])
    ev = ~cal
    clear = clear_sky_daily(LAT[site])
    omega = E[cal].sum() / clear[doy[cal]].sum()
    node = Node2(cap_h=2000.0)
    lo, hi = 1e-6, 1.0
    for _ in range(50):
        mid = (lo + hi) / 2
        rep = np.vstack([E[cal]] * 3) * mid
        lo, hi = (mid, hi) if run(node, rep, rep, Const(0.4), soc0=1.0)["downtime"] > 0 else (lo, mid)
    scale = hi
    Hc, He = E[cal] * scale, E[ev] * scale
    ein = clear * omega * scale
    hist, dev = Hc.sum(axis=1), doy[ev]
    cf = 0.5
    for f in np.arange(1.0, 0.49, -0.05):
        if run(node, Hc, Hc, FHC(node, ein, doy[cal], hist, doy[cal], scale="calib", calib_factor=f), soc0=1.0)["downtime"] == 0:
            cf = round(float(f), 2)
            break
    P = ewma(E) * scale
    managers = {
        "LT-ENO": LTENO(node, ein, dev, hist, doy[cal], design_dc=0.4),
        "FHC plain": FHC(node, ein, dev, hist, doy[cal], scale="none"),
        "FHC fig6 estimate": FHC(node, ein, dev, hist, doy[cal], scale="fig6_estimate"),
        "FHC fig6 use": FHC(node, ein, dev, hist, doy[cal], scale="fig6_use"),
        "FHC calibrated": FHC(node, ein, dev, hist, doy[cal], scale="calib", calib_factor=cf),
        "Kansal text EWMA": Kansal(node, follow_text=True),
        "LQ-Tracker": LQTracker(node),
        "RLMan R3": RLMan(node, clamp="psi"),
        "Reactive": Reactive(node),
    }
    bm = solve(Node2(cap_h=2000.0, d_min=0.0), He.reshape(-1), soc0=1.0)["duty_mean"]
    total_J = node.Pc * He.size * node.T_s
    res = {"bound_free": bm, "omega": omega, "calib_factor": cf}
    for name, m in managers.items():
        r = run(node, He, P[ev], m, soc0=1.0)
        r["duty_adj"] = r["duty_mean"] - (1.0 - r["soc_end"]) * node.cap_J / total_J
        r["frac_bound"] = r["duty_mean"] / bm
        res[name] = r
    out["seasonal"] = res


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    site = sys.argv[1]
    dry = "--dry-run-exploration" in sys.argv  # code check on exploration years only (2016-2019); never confirmation data
    YC, YT, YS, YE = (2016, 2018, 2019, (2017, 2018, 2019)) if dry else (2020, 2021, 2022, (2021, 2022, 2023))
    odir = "results/confirm_dryrun" if dry else "results/confirm"
    os.makedirs(odir, exist_ok=True)
    years = sorted({YC, YT, YS, *YE})
    out = {"site": site, "dry_run": dry, "completeness": {y: year_ok(site, y) for y in years}}
    ok = {y: v[0] for y, v in out["completeness"].items()}
    print(site, out["completeness"], flush=True)
    if ok[YT] and ok[YS]:
        diurnal(site, out, YT, YS)
    else:
        out["diurnal_skipped"] = "completeness rule"
    if ok[YC] and all(ok[y] for y in YE):
        seasonal(site, out, YC, YE)
    else:
        out["seasonal_skipped"] = "completeness rule"
    json.dump(out, open(f"{odir}/{site}.json", "w"), default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o), indent=1)
    print("written", site)


if __name__ == "__main__":
    main()
