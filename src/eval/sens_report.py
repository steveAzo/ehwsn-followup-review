"""Report of the post-hoc sensitivity analyses (revision 1, 2026-12-04) -> results/SENSITIVITY.md.

Not part of the frozen confirmation. The verdict logic of the frozen confirm_verdicts.py (outdoor) and
confirm_verdicts_other.py (all traces) is restated here for any set of result files; applied to the registered results
(results/confirm, results/confirm_other) it must reproduce the registered verdicts, and the script stops if it does not.
Sections:
  1. the 'base' node variant reproduces the registered grids exactly;
  2. verdicts of the grid-dependent hypotheses under each analysis, beside the registered verdicts;
  3. the finer storage x leakage grid: where the rankings reverse;
  4. moving-block bootstrap (blocks of 7 days) of the key paired comparisons, from the daily duty of the base runs.
Usage (from Paper6): python -I src/eval/sens_report.py
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

NUM = ("ratio", "cap_h", "leak", "duty_mean", "downtime", "bound_free", "bound_guar", "duty_day_min", "wasted")
LEARN = ("rf_learn", "gbt_learn", "mlp_learn")


def grid(rows):
    g = pd.DataFrame(rows)
    for c in NUM:
        if c in g:
            g[c] = pd.to_numeric(g[c], errors="coerce")
    return g


def pick(g, ratio, cap, leak, manager, predictor=None):
    x = g[(g.ratio == ratio) & (g.cap_h == cap) & (g.leak == leak) & (g.manager == manager)]
    if predictor is not None:
        x = x[x.predictor == predictor]
    return x.iloc[0]


def load_set(outdoor_dir, other_dir=None):
    """Traces keyed 'BMS' (outdoor) or 'indoor:pos06' / 'thermal:TP004_env1'."""
    T = {}
    for f in sorted(glob.glob(f"{outdoor_dir}/*.json")):
        j = json.load(open(f))
        if "grid" in j:
            T[j["site"]] = dict(j, outdoor=True, g=grid(j["grid"]))
    if other_dir:
        for f in sorted(glob.glob(f"{other_dir}/*.json")):
            j = json.load(open(f))
            if "grid" in j:
                T[f"{j['kind']}:{j['name']}"] = dict(j, outdoor=False, g=grid(j["grid"]))
    return T


# ---- verdict logic (restated from the frozen scripts; thresholds and settings unchanged) ----

def h2(j):
    g, r = j["g"], []
    for ratio in (0.3, 0.6):
        for cap in (24, 72):
            o, e = pick(g, ratio, cap, 0.0, "kansal", "oracle").duty_mean, pick(g, ratio, cap, 0.0, "kansal", "ewma").duty_mean
            r.append((o - e) / e)
    return max(r) < 0.05, f"{max(r):.3f}"


def h3(j):
    g, ok, m = j["g"], True, []
    for ratio in (0.6, 1.2):
        x = pick(g, ratio, 2, 0.0, "kansal", "oracle")
        ok &= bool(x.downtime >= 0.05 and x.bound_guar >= x.duty_mean)
        m.append(f"{x.downtime:.3f}")
    return ok, "down " + "/".join(m)


def h4_out(j):
    g = j["g"]
    a1 = pick(g, 0.3, 72, 0.01, "reactive").duty_mean < pick(g, 0.3, 72, 0.01, "kansal", "ewma").duty_mean
    a2 = pick(g, 1.2, 72, 0.0, "reactive").duty_mean > pick(g, 1.2, 72, 0.0, "kansal", "ewma").duty_mean
    return bool(a1 and a2), f"leak {a1}, plentiful {a2}"


def h4_leak(j):
    g = j["g"]
    a, b = pick(g, 0.3, 72, 0.01, "reactive").duty_mean, pick(g, 0.3, 72, 0.01, "kansal", "ewma").duty_mean
    return bool(a < b), f"{a:.3f} vs {b:.3f}"


def h5(j):
    g, m = j["g"], 0
    for _, y in g[g.predictor == "ewma"].groupby(["ratio", "cap_h", "leak"]):
        a, b = y[y.manager == "kansal"].duty_mean.iloc[0], y[y.manager == "kansal_text"].duty_mean.iloc[0]
        m = max(m, abs(a - b) / max(min(a, b), 1e-9))
    return m >= 0.05, f"{m:.3f}"


def h7(j):
    g = j["g"]
    cls = min(("ewma", "mean4"), key=lambda p: j["dayahead_nmae"][p])
    lrn = min(LEARN, key=lambda p: j["dayahead_nmae"][p])
    dt = du = 0
    for _, y in g[(g.manager == "kansal") & (g.cap_h >= 8)].groupby(["ratio", "cap_h", "leak"]):
        a, b = y[y.predictor == cls].iloc[0], y[y.predictor == lrn].iloc[0]
        dt, du = max(dt, abs(b.downtime - a.downtime)), max(du, abs(b.duty_mean - a.duty_mean) / max(a.duty_mean, 1e-9))
    return bool(dt < 0.01 and du < 0.05), f"dt {dt:.4f}, duty {du:.3f}"


def h9(j):
    dts = [pick(j["g"], r, 2, 0.0, "lqtracker").downtime for r in (0.3, 0.6, 1.2)]
    return min(dts) >= 0.10, f"min down {min(dts):.3f}"


def h10(j):
    x = pick(j["g"], 0.3, 72, 0.01, "lqtracker")
    return bool(x.duty_mean / x.bound_free < 0.5), f"{x.duty_mean / x.bound_free:.3f}"


def h11(j):
    g = j["g"]
    fb = lambda x: x.duty_mean / x.bound_free  # noqa: E731
    bat = max(fb(pick(g, 1.2, 72, 0.0, "reactive")), fb(pick(g, 1.2, 72, 0.0, "lqtracker")))
    kan = max(fb(pick(g, 1.2, 72, 0.0, "kansal", "ewma")), fb(pick(g, 1.2, 72, 0.0, "kansal_text", "ewma")))
    kt = fb(pick(g, 0.3, 24, 0.01, "kansal_text", "ewma"))
    bat2 = max(fb(pick(g, 0.3, 24, 0.01, "reactive")), fb(pick(g, 0.3, 24, 0.01, "lqtracker")))
    return bool(bat > kan and kt > bat2), f"(a) {bat:.3f} vs {kan:.3f}; (b) {kt:.3f} vs {bat2:.3f}"


def h1(T):
    base = ["last", "yesterday", "ewma", "rf_learn", "gbt_learn", "mlp_learn"]
    S = {k: j for k, j in T.items() if "H1" in j}
    wd = {k: min(base + ["wcma", "pro_energy"], key=lambda p: j["H1"][p]["nmae"]) for k, j in S.items()}
    wt = {k: min(base + ["wcma_tuned", "pro_energy_tuned"], key=lambda p: j["H1"][p]["nmae"]) for k, j in S.items()}
    ok = len(set(wd.values())) > 1 and len(set(wt.values())) > 1
    return ok, ([] if ok else ["same winner on every trace"]), {"winners": pd.Series(wd).value_counts().to_dict()}


def h6(j):
    m = j["H6"]["median"]
    return bool(m > 0.098), f"{m:.3f}"


def h12(j):
    h = j["H12"]
    sp = [max(h[f"{c}h_{r}"] for r in ("mean", "update", "psi")) - min(h[f"{c}h_{r}"] for r in ("mean", "update", "psi")) for c in (2, 24)]
    return max(sp) >= 0.10, f"{max(sp):.3f}"


# hypothesis -> (function, scope); scope 'out' = outdoor traces, 'all' = every trace, 'H4' = outdoor both parts + leakage part elsewhere
GRID_H = {"H2": (h2, "out"), "H3": (h3, "out"), "H4": (None, "H4"), "H5": (h5, "all"), "H7": (h7, "all"),
          "H9": (h9, "out"), "H10": (h10, "all"), "H11": (h11, "out")}
REG_ALL = {"H1": "supported", "H2": "supported", "H3": "not supported", "H4": "supported", "H5": "not supported",
           "H6": "not supported", "H7": "not supported", "H9": "supported", "H10": "supported", "H11": "supported",
           "H12": "supported"}  # registered final verdicts (results/CONFIRMATION_SUMMARY.md); checked below


def verdicts(T, hyps):
    out = {}
    for h in hyps:
        per = {}
        if h == "H1":
            ok, fails, info = h1(T)
            out[h] = ("supported" if ok else "not supported", fails, info)
            continue
        for k, j in T.items():
            if h == "H4":
                per[k] = h4_out(j) if j["outdoor"] else h4_leak(j)
            elif h == "H6":
                if j["outdoor"] and "H6" in j:
                    per[k] = h6(j)
            elif h == "H12":
                if j["outdoor"] and "H12" in j:
                    per[k] = h12(j)
            else:
                f, scope = GRID_H[h]
                if scope == "all" or j["outdoor"]:
                    if h == "H7" and not any(p in set(j["g"].predictor) for p in LEARN):
                        continue
                    per[k] = f(j)
        if not per:
            continue
        fails = [k for k, v in per.items() if not v[0]]
        out[h] = ("supported" if not fails else "not supported", fails, {k: v[1] for k, v in per.items()})
    return out


def cell(v):
    if v is None:
        return "-"
    if v[0] == "supported" or not v[1]:
        return "S"
    m = v[2] if isinstance(v[2], dict) else {}
    real = [x for x in v[1] if "nan" not in str(m.get(x, ""))]
    undef = [x for x in v[1] if "nan" in str(m.get(x, ""))]
    parts = [short(x) for x in real] + [short(x) + " undefined" for x in undef]
    return f"N ({', '.join(parts)})"  # the frozen logic counts an undefined value as a failure


def short(k):
    return k.replace("indoor:", "").replace("thermal:", "").replace("same winner on every trace", "one winner")


# ---- bootstrap ----

def mbb_idx(n, rng, block=7):
    starts = rng.integers(0, n, size=int(np.ceil(n / block)))
    return (starts[:, None] + np.arange(block)[None, :]).ravel()[:n] % n


def boot(D, stat, B=2000, seed=20261204):
    n = len(next(iter(D.values())))
    rng = np.random.default_rng(seed)
    pt = stat({k: np.asarray(v) for k, v in D.items()}, np.arange(n))
    bs = np.array([stat(D, mbb_idx(n, rng)) for _ in range(B)])
    return pt, np.percentile(bs, 2.5), np.percentile(bs, 97.5)


def daily_tests(name, D, outdoor, dayahead):
    D = {k: np.asarray(v) for k, v in D.items()}
    m = lambda key, i: D[key][i].mean()  # noqa: E731
    tests = []
    if outdoor:
        def s2(_, i):
            return max((m(f"{r}|{c}|0.0|kansal|oracle", i) - m(f"{r}|{c}|0.0|kansal|ewma", i)) / m(f"{r}|{c}|0.0|kansal|ewma", i)
                       for r in (0.3, 0.6) for c in (24, 72))
        tests.append(("H2", "max relative duty gain, oracle over EWMA (Kansal)", s2, "< 0.05"))

        def s11a(_, i):
            return max(m("1.2|72|0.0|reactive|-", i), m("1.2|72|0.0|lqtracker|-", i)) - max(m("1.2|72|0.0|kansal|ewma", i), m("1.2|72|0.0|kansal_text|ewma", i))
        tests.append(("H11a", "battery-reactive minus Kansal duty, ratio 1.2, 72 h", s11a, "> 0"))

        def s11b(_, i):
            return m("0.3|24|0.01|kansal_text|ewma", i) - max(m("0.3|24|0.01|reactive|-", i), m("0.3|24|0.01|lqtracker|-", i))
        tests.append(("H11b", "Kansal (text) minus battery-reactive duty, ratio 0.3, 24 h, 1%/h", s11b, "> 0"))

    def s4(_, i):
        return m("0.3|72|0.01|reactive|-", i) - m("0.3|72|0.01|kansal|ewma", i)
    tests.append(("H4", "reactive minus Kansal duty, ratio 0.3, 72 h, 1%/h", s4, "< 0"))
    settings = sorted({tuple(k.split("|")[:3]) for k in D})

    def s5(_, i):
        return max(abs(m(f"{r}|{c}|{l}|kansal|ewma", i) - m(f"{r}|{c}|{l}|kansal_text|ewma", i)) /
                   min(m(f"{r}|{c}|{l}|kansal|ewma", i), m(f"{r}|{c}|{l}|kansal_text|ewma", i)) for r, c, l in settings)
    tests.append(("H5", "max relative difference between Kansal's readings", s5, ">= 0.05"))
    cls = min(("ewma", "mean4"), key=lambda p: dayahead[p])
    lrn = min(LEARN, key=lambda p: dayahead[p])

    def s7(_, i):
        return max(abs(m(f"{r}|{c}|{l}|kansal|{lrn}", i) - m(f"{r}|{c}|{l}|kansal|{cls}", i)) / m(f"{r}|{c}|{l}|kansal|{cls}", i)
                   for r, c, l in settings if float(c) >= 8)
    tests.append(("H7 (duty part)", f"max relative duty change, {lrn} vs {cls} (Kansal, >= 8 h)", s7, "< 0.05"))
    rows = []
    for h, what, f, thr in tests:
        pt, lo, hi = boot(D, f)
        op, t = thr.split()
        t = float(t)
        side = (lambda x: x < t) if op == "<" else (lambda x: x > t) if op == ">" else (lambda x: x >= t)
        robust = "yes" if side(lo) == side(hi) == side(pt) else "no"
        rows.append((name, h, what, pt, lo, hi, thr, "holds" if side(pt) else "fails", robust))
    return rows


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    L = []
    p = L.append
    p("# Sensitivity analyses of Part II (post hoc, revision 1, 2026-12-04)\n")
    p("Generated by src/eval/sens_report.py from results/sens/ (runs: src/eval/sensitivity.py via src/eval/run_sens.sh). "
      "None of these analyses was registered. The registered verdicts (results/CONFIRMATION_SUMMARY.md) remain the primary result; "
      "this report asks whether the grid-dependent findings survive the changes the reviewers asked about.\n")

    # registered verdicts through the restated logic: must reproduce
    REG = load_set("results/confirm", "results/confirm_other")
    allh = ["H1", "H2", "H3", "H4", "H5", "H6", "H7", "H9", "H10", "H11", "H12"]
    vr = verdicts(REG, allh)
    bad = [h for h in allh if vr[h][0] != REG_ALL[h]]
    if bad:
        raise SystemExit(f"restated verdict logic does not reproduce the registered verdicts: {bad}")
    REGO = {k: v for k, v in REG.items() if v["outdoor"]}
    vro = verdicts(REGO, allh)

    # 1. reproduction check
    p("## 1. The base node variant reproduces the registered grids\n")
    diffs = []
    for k, j in REG.items():
        f = f"results/sens/node_base/{k}.json" if j["outdoor"] else f"results/sens/node_base/other/{k.replace(':', '_')}.json"
        b = grid(json.load(open(f))["grid"])
        r = j["g"]
        key = ["ratio", "cap_h", "leak", "manager", "predictor"]
        mm = r.merge(b, on=key, suffixes=("_r", "_b"))
        fields = [c for c in ("downtime", "duty_mean", "duty_up_mean", "duty_p5", "duty_day_min", "wasted", "soc_end", "bound_free", "bound_guar") if c + "_r" in mm and c + "_b" in mm]
        d = max(float((pd.to_numeric(mm[c + "_r"]) - pd.to_numeric(mm[c + "_b"])).abs().max()) for c in fields)
        diffs.append((k, len(r), len(mm), d))
    p("| Trace | Registered rows | Matched rows | Largest absolute difference, any field |\n|---|---|---|---|")
    for k, n, m_, d in diffs:
        p(f"| {k} | {n} | {m_} | {d:.2e} |")
    p("")

    # 2. verdicts
    p("## 2. Verdicts of the grid-dependent hypotheses under each analysis\n")
    p("S = supported, N = not supported (failing traces in brackets). The verdict logic is that of the frozen scripts, restated in this "
      "script and checked: applied to the registered results it reproduces every registered verdict. Scope as registered: H2, H3, H9, "
      "H11 outdoor; H5, H7, H10 every trace; H4 both parts outdoor and the leakage part elsewhere. Node variants change only the node; "
      "H1, H6, H8, H12, and H13-H16 do not depend on the storage grid or were not re-run, so they are not repeated there.\n")
    cols = [("Registered (16 traces)", vr)]
    A = {}
    for v in ("eta06", "eta095", "conv1", "conv5", "sleep01", "sleep1", "combined"):
        T = load_set(f"results/sens/node_{v}", f"results/sens/node_{v}/other")
        A[v] = verdicts(T, ["H2", "H3", "H4", "H5", "H7", "H9", "H10", "H11"])
    names = {"eta06": "Storage efficiency 0.6", "eta095": "Storage efficiency 0.95", "conv1": "Converter overhead 1%",
             "conv5": "Converter overhead 5%", "sleep01": "Sleep power 0.1%", "sleep1": "Sleep power 1%",
             "combined": "Combined (0.7, 1%, 0.1%)"}
    hs = ["H2", "H3", "H4", "H5", "H7", "H9", "H10", "H11"]
    p("### 2a. Node variants (16 traces)\n")
    p("Variants: storage charge-discharge efficiency (registered 0.8); converter overhead q, output = max(0.9 P_in - q P_c, 0), so the "
      "efficiency falls at low input power (registered: ideal conversion); sleep power drawn in every slot as a share of the active "
      "power P_c (registered 0). Harvest is scaled to the ratio before conversion; the bound is recomputed under the same node. "
      "'Undefined': with a sleep draw, the bound has no feasible schedule at Tucson whenever the storage is small or leaky, because "
      "no store can supply the sleep draw through the 105 dark days of the 2022 instrument outage; the verdicts that divide by the "
      "bound (H10, H11) are then undefined there. The frozen logic counts an undefined value as a failure (as for the registered "
      "H6 at Tucson), so these cells read N, but no measured value failed. No other trace has an infeasible bound.\n")
    p("| H | Registered | " + " | ".join(names[v] for v in A) + " |\n|---|---|" + "---|" * len(A))
    for h in hs:
        p(f"| {h} | {cell(vr[h])} | " + " | ".join(cell(A[v].get(h)) for v in A) + " |")
    p("")
    p("Measured values per trace (variant: H2 max relative oracle gain; H5 max relative difference of the readings; H7 learning vs classic; H10 fraction of bound):\n")
    for v in A:
        p(f"- {names[v]}: H2 {A[v]['H2'][2]}; H5 {A[v]['H5'][2]}; H7 {A[v]['H7'][2]}; H10 {A[v]['H10'][2]}; H11 {A[v]['H11'][2]}")
    p(f"- Registered: H2 {vr['H2'][2]}; H5 {vr['H5'][2]}; H7 {vr['H7'][2]}; H10 {vr['H10'][2]}; H11 {vr['H11'][2]}")
    p("")

    p("### 2b. Test year and slot length (six outdoor stations)\n")
    p("Test year 2023: tuning and training on 2022 (which contains the Tucson outage), testing on 2023, with the frozen diurnal code "
      "(confirm.diurnal). Slots: the registered grid with classic predictors and the oracle on 15- or 60-minute slots instead of 30 "
      "(no learning predictors, so H7 is not tested). Compared with the registered verdicts on the same six stations.\n")
    Y = load_set("results/sens/year2023")
    vy = verdicts(Y, ["H1", "H2", "H3", "H4", "H6", "H5", "H7", "H9", "H10", "H11", "H12"])
    S60 = load_set_slots(60)
    S15 = load_set_slots(15)
    v60 = verdicts(S60, ["H2", "H3", "H4", "H5", "H9", "H10", "H11"])
    v15 = verdicts(S15, ["H2", "H3", "H4", "H5", "H9", "H10", "H11"])
    p("| H | Registered (outdoor) | Test year 2023 | 60-minute slots | 15-minute slots |\n|---|---|---|---|---|")
    for h in ["H1", "H2", "H3", "H4", "H5", "H6", "H7", "H9", "H10", "H11", "H12"]:
        p(f"| {h} | {cell(vro.get(h))} | {cell(vy.get(h))} | {cell(v60.get(h))} | {cell(v15.get(h))} |")
    p("")
    for lab, vv in (("Registered (outdoor)", vro), ("Test year 2023", vy), ("60-minute slots", v60), ("15-minute slots", v15)):
        p(f"- {lab}: " + "; ".join(f"{h} {vv[h][2]}" for h in ("H2", "H3", "H5", "H6", "H7", "H9", "H12") if h in vv))
    p("")

    # 3. fine grid
    p("## 3. Finer storage and leakage grid (16 traces)\n")
    p("Storage 1, 2, 4, 8, 16, 24, 48, 72, 168 h; leakage 0, 0.1, 0.5, 1, 2% per hour; harvest-to-load ratio 0.3, 0.6, 1.2; managers "
      "Kansal (both readings, EWMA), reactive, LQ-Tracker, RLMan (reading R3); base node.\n")
    F = []
    for f in sorted(glob.glob("results/sens/fine/*.json")):
        j = json.load(open(f))
        g = grid(j["grid"])
        g["trace"] = j["trace"]
        F.append(g)
    F = pd.concat(F)
    F["frac"] = F.duty_mean / F.bound_free
    F["outdoor"] = ~F.trace.str.contains("_")
    piv = F.pivot_table(index=["trace", "ratio", "cap_h", "leak"], columns="manager", values="duty_mean").reset_index()
    piv["kan"] = piv[["kansal", "kansal_text"]].max(axis=1)
    piv["rev"] = piv.reactive < piv.kansal
    p("### 3a. Reactive against Kansal (EWMA): share of settings in which reactive has the lower duty (the leakage reversal of H4)\n")
    t = piv.pivot_table(index="cap_h", columns="leak", values="rev", aggfunc="mean")
    p("| Storage (h) | " + " | ".join(f"leak {l * 100:g}%/h" for l in t.columns) + " |\n|---|" + "---|" * len(t.columns))
    for c, r in t.iterrows():
        p(f"| {c:g} | " + " | ".join(f"{x:.0%}" for x in r) + " |")
    p("\nThe same share by harvest-to-load ratio, storage of at least 24 h (16 traces x 4 storage sizes per cell):\n")
    t = piv[piv.cap_h >= 24].pivot_table(index="ratio", columns="leak", values="rev", aggfunc="mean")
    p("| Ratio | " + " | ".join(f"leak {l * 100:g}%/h" for l in t.columns) + " |\n|---|" + "---|" * len(t.columns))
    for c, r in t.iterrows():
        p(f"| {c:g} | " + " | ".join(f"{x:.0%}" for x in r) + " |")
    p("")
    p("### 3b. Best manager by duty (share of trace x ratio settings)\n")
    mcols = ["kansal", "kansal_text", "reactive", "lqtracker", "rlman"]
    piv["best"] = piv[mcols].idxmax(axis=1)
    t = piv.groupby(["cap_h", "leak"]).best.value_counts(normalize=True).unstack(fill_value=0)
    p("| Storage (h) | Leak (%/h) | " + " | ".join(t.columns) + " |\n|---|---|" + "---|" * len(t.columns))
    for (c, l), r in t.iterrows():
        p(f"| {c:g} | {l * 100:g} | " + " | ".join(f"{x:.0%}" for x in r) + " |")
    nwin = piv.groupby("trace").best.nunique()
    p(f"\nDistinct best managers per trace over the 135 settings: min {nwin.min()}, max {nwin.max()}; "
      f"traces with a single best manager everywhere: {int((nwin == 1).sum())} of {len(nwin)}.\n")
    p("### 3c. LQ-Tracker: downtime and fraction of the free bound by storage (median over traces and ratios; no leakage and 1%/h)\n")
    lq = F[F.manager == "lqtracker"]
    t = lq[lq.leak.isin([0.0, 0.01])].groupby(["leak", "cap_h"]).agg(down=("downtime", "median"), frac=("frac", "median"),
                                                                      down_max=("downtime", "max")).reset_index()
    p("| Leak (%/h) | Storage (h) | Median downtime | Largest downtime | Median fraction of bound |\n|---|---|---|---|---|")
    for _, r in t.iterrows():
        p(f"| {r.leak * 100:g} | {r.cap_h:g} | {r.down:.3f} | {r.down_max:.3f} | {r.frac:.3f} |")
    p("")
    kd = piv.assign(d=(piv.kansal - piv.kansal_text).abs() / piv[["kansal", "kansal_text"]].min(axis=1))
    p("### 3d. Kansal's two readings\n")
    p(f"Largest relative difference per trace over the fine grid: median {kd.groupby('trace').d.max().median():.3f}, "
      f"range {kd.groupby('trace').d.max().min():.3f}-{kd.groupby('trace').d.max().max():.3f}; share of settings with a difference of "
      f"at least 5%: {(kd.d >= 0.05).mean():.0%}.\n")
    rm = F[F.manager == "rlman"]
    p("### 3e. Fraction of the free bound by manager (median over all fine-grid settings)\n")
    t = F.groupby(["manager", "outdoor"]).frac.median().unstack()
    p("| Manager | Indoor and thermal | Outdoor |\n|---|---|---|")
    for mgr, r in t.iterrows():
        p(f"| {mgr} | {r[False]:.3f} | {r[True]:.3f} |")
    p("")
    _ = rm

    # 4. bootstrap
    p("## 4. Uncertainty of the key paired comparisons (moving-block bootstrap)\n")
    p("Daily mean duty of the base runs (registered grid, base node) resampled in circular blocks of 7 days, 2,000 replicates, seed "
      "20261204; percentile 95% intervals. The statistic is recomputed on each replicate exactly as the hypothesis defines it (for "
      "maxima, the maximum over settings on the same resampled days). This captures day-to-day weather variation of the outcome; the "
      "simulation itself is not re-run on resampled days. Robust = the whole interval lies on the same side of the threshold as the "
      "point estimate. For statistics that are maxima over settings (H2, H5, H7), the bootstrap distribution is shifted upward, so "
      "their intervals are conservative for 'below the threshold' and lenient for 'above it'.\n")
    rows = []
    for k, j in REG.items():
        f = f"results/sens/daily/{k}.json" if j["outdoor"] else f"results/sens/daily/{k.replace(':', '_')}.json"
        if os.path.exists(f):
            rows += daily_tests(k, json.load(open(f)), j["outdoor"], j["dayahead_nmae"])
    B = pd.DataFrame(rows, columns=["trace", "H", "statistic", "estimate", "lo", "hi", "threshold", "point", "robust"])
    p("| Trace | H | Estimate | 95% interval | Threshold | Point estimate | Robust |\n|---|---|---|---|---|---|---|")
    for _, r in B.iterrows():
        p(f"| {r.trace} | {r.H} | {r.estimate:.3f} | {r.lo:.3f} to {r.hi:.3f} | {r.threshold} | {r.point} | {r.robust} |")
    p("")
    s = B.groupby("H").agg(n=("robust", "size"), robust=("robust", lambda x: (x == "yes").sum()),
                           holds=("point", lambda x: (x == "holds").sum()))
    p("Summary by comparison (traces where the point estimate meets the threshold; traces where the whole interval is on the same side):\n")
    p("| H | Traces | Point estimate meets threshold | Interval on the same side |\n|---|---|---|---|")
    for h, r in s.iterrows():
        p(f"| {h} | {r.n} | {r.holds} | {r.robust} |")
    nr = B[B.robust == "no"]
    p("\nComparisons whose interval crosses the threshold: " + ("; ".join(f"{r.trace} {r.H} ({r.estimate:.3f}, {r.lo:.3f} to {r.hi:.3f})" for _, r in nr.iterrows()) or "none") + ".\n")
    B.to_csv("results/sens/bootstrap.csv", index=False)
    open("results/SENSITIVITY.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


def load_set_slots(minutes):
    T = {}
    for f in sorted(glob.glob(f"results/sens/slots{minutes}/*.json")):
        j = json.load(open(f))
        T[j["site"]] = dict(j, outdoor=True, g=grid(j["grid"]))
    return T


if __name__ == "__main__":
    main()
