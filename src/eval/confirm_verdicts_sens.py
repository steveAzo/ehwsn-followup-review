"""SENSITIVITY copy of the frozen confirm_verdicts.py (logic unchanged): adds --dir DIR and --exclude SITE,SITE.
Used for the disclosed post-hoc analyses (UAT 2022 instrument outage; MIDC sentinels). Original docstring:
Verdicts for the frozen hypotheses from results/confirm/*.json (or results/confirm_dryrun with --dry).
Each test applies the registered wording in hypotheses/H_PART2.md (including amendments). A hypothesis is supported
only if its condition holds on every trace named; failing traces are listed. H8 (indoor) and the 'every confirmation
trace' parts that include indoor and thermal traces are reported as pending until those traces are added.
Usage (from Paper6): python -I src/eval/confirm_verdicts.py [--dry] > results/CONFIRMATION.md
"""
import glob
import json
import sys

import pandas as pd


def load(d):
    out = {}
    for f in sorted(glob.glob(f"{d}/*.json")):
        j = json.load(open(f))
        out[j["site"]] = j
    return out


def grid(j):
    g = pd.DataFrame(j["grid"])
    for c in ("ratio", "cap_h", "leak", "duty_mean", "downtime", "bound_free", "bound_guar"):
        g[c] = pd.to_numeric(g[c], errors="coerce")
    return g


def pick(g, ratio, cap, leak, manager, predictor=None):
    x = g[(g.ratio == ratio) & (g.cap_h == cap) & (g.leak == leak) & (g.manager == manager)]
    if predictor is not None:
        x = x[x.predictor == predictor]
    return x.iloc[0]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = sys.argv[sys.argv.index("--dir") + 1] if "--dir" in sys.argv else "results/confirm"
    excl = set(sys.argv[sys.argv.index("--exclude") + 1].split(",")) if "--exclude" in sys.argv else set()
    S = {k: v for k, v in load(d).items() if k not in excl}
    di = {k: v for k, v in S.items() if "grid" in v}
    se = {k: v for k, v in S.items() if "seasonal" in v}
    V = []

    def verdict(h, text, per):
        fails = [k for k, ok in per.items() if not ok[0]]
        V.append((h, text, "supported" if per and not fails else ("no traces" if not per else "not supported"),
                  "; ".join(f"{k}: {v[1]}" for k, v in per.items()), ", ".join(fails) or "-"))

    # H1: no single predictor best on every trace (defaults set and tuned set separately)
    base = ["last", "yesterday", "ewma", "rf_learn", "gbt_learn", "mlp_learn"]
    win_d = {k: min(base + ["wcma", "pro_energy"], key=lambda p: j["H1"][p]["nmae"]) for k, j in di.items()}
    win_t = {k: min(base + ["wcma_tuned", "pro_energy_tuned"], key=lambda p: j["H1"][p]["nmae"]) for k, j in di.items()}
    ok = len(set(win_d.values())) > 1 and len(set(win_t.values())) > 1
    V.append(("H1", "No single predictor has the lowest one-step nMAE on every trace (defaults; tuned)", "supported" if ok else "not supported",
              f"winners (defaults): {win_d}; winners (tuned): {win_t}", "-" if ok else "same winner on all outdoor traces"))
    per = {}
    for k, j in di.items():
        g = grid(j)
        r = []
        for ratio in (0.3, 0.6):
            for cap in (24, 72):
                o, e = pick(g, ratio, cap, 0.0, "kansal", "oracle").duty_mean, pick(g, ratio, cap, 0.0, "kansal", "ewma").duty_mean
                r.append((o - e) / e)
        per[k] = (max(r) < 0.05, f"max rel gain {max(r):.3f}")
    verdict("H2", "Kansal, >=24 h, no leakage, ratios 0.3/0.6: oracle duty exceeds EWMA by < 5%", per)
    per = {}
    for k, j in di.items():
        g = grid(j)
        c = []
        for ratio in (0.6, 1.2):
            x = pick(g, ratio, 2, 0.0, "kansal", "oracle")
            c.append((x.downtime >= 0.05 and x.bound_guar >= x.duty_mean, f"r{ratio}: down {x.downtime:.3f}, guar bound {x.bound_guar:.3f} vs {x.duty_mean:.3f}"))
        per[k] = (all(t[0] for t in c), "; ".join(t[1] for t in c))
    verdict("H3", "Kansal, 2 h, ratios 0.6/1.2: oracle downtime >= 5% and service-guaranteed bound >= Kansal-oracle duty", per)
    per = {}
    for k, j in di.items():
        g = grid(j)
        a1 = pick(g, 0.3, 72, 0.01, "reactive").duty_mean < pick(g, 0.3, 72, 0.01, "kansal", "ewma").duty_mean
        a2 = pick(g, 1.2, 72, 0.0, "reactive").duty_mean > pick(g, 1.2, 72, 0.0, "kansal", "ewma").duty_mean
        per[k] = (a1 and a2, f"leak case {a1}, plentiful case {a2}")
    verdict("H4", "Leakage reverses the ranking of reactive vs Kansal (outdoor part)", per)
    per = {}
    for k, j in di.items():
        g = grid(j)
        m = 0
        for (ratio, cap, leak), x in g[g.predictor == "ewma"].groupby(["ratio", "cap_h", "leak"]):
            a = x[x.manager == "kansal"].duty_mean.iloc[0]
            b = x[x.manager == "kansal_text"].duty_mean.iloc[0]
            m = max(m, abs(a - b) / max(min(a, b), 1e-9))
        per[k] = (m >= 0.05, f"max rel difference {m:.3f}")
    verdict("H5", "The two readings of Kansal's Algorithm 1 differ by >= 5% in some setting (outdoor part)", per)
    per = {k: (j["H6"]["median"] > 0.098, f"median {j['H6']['median']:.3f}") for k, j in di.items()}
    verdict("H6", "WCMA median error (paper definition and parameters, 45-day windows) > 0.098", per)
    per = {}
    for k, j in di.items():
        g = grid(j)
        cls = min(("ewma", "mean4"), key=lambda p: j["dayahead_nmae"][p])
        lrn = min(("rf_learn", "gbt_learn", "mlp_learn"), key=lambda p: j["dayahead_nmae"][p])
        worst_dt = worst_du = 0
        for (ratio, cap, leak), x in g[(g.manager == "kansal") & (g.cap_h >= 8)].groupby(["ratio", "cap_h", "leak"]):
            a, b = x[x.predictor == cls].iloc[0], x[x.predictor == lrn].iloc[0]
            worst_dt = max(worst_dt, abs(b.downtime - a.downtime))
            worst_du = max(worst_du, abs(b.duty_mean - a.duty_mean) / a.duty_mean)
        per[k] = (worst_dt < 0.01 and worst_du < 0.05, f"{lrn} vs {cls}: max downtime change {worst_dt:.4f}, max duty change {worst_du:.3f}")
    verdict("H7", "Best learning day-ahead vs best classic day-ahead in Kansal (>=8 h): downtime < 1 pp, duty < 5% (outdoor part)", per)
    V.append(("H8", "Indoor persistence within 10% of best predictor", "pending (indoor traces)", "-", "-"))
    per = {}
    for k, j in di.items():
        g = grid(j)
        dts = [pick(g, r, 2, 0.0, "lqtracker").downtime for r in (0.3, 0.6, 1.2)]
        per[k] = (min(dts) >= 0.10, f"downtime {[round(float(x), 3) for x in dts]}")
    verdict("H9", "LQ-Tracker, 2 h: downtime >= 10% at each ratio", per)
    per = {}
    for k, j in di.items():
        x = pick(grid(j), 0.3, 72, 0.01, "lqtracker")
        per[k] = (x.duty_mean / x.bound_free < 0.5, f"fraction of bound {x.duty_mean / x.bound_free:.3f}")
    verdict("H10", "LQ-Tracker, ratio 0.3, 72 h, 1% leakage: < 50% of the free bound (outdoor part)", per)
    per = {}
    for k, j in di.items():
        g = grid(j)
        fb = lambda x: x.duty_mean / x.bound_free  # noqa: E731
        bat = max(fb(pick(g, 1.2, 72, 0.0, "reactive")), fb(pick(g, 1.2, 72, 0.0, "lqtracker")))
        kan = max(fb(pick(g, 1.2, 72, 0.0, "kansal", "ewma")), fb(pick(g, 1.2, 72, 0.0, "kansal_text", "ewma")))
        kt = fb(pick(g, 0.3, 24, 0.01, "kansal_text", "ewma"))
        bat2 = max(fb(pick(g, 0.3, 24, 0.01, "reactive")), fb(pick(g, 0.3, 24, 0.01, "lqtracker")))
        per[k] = (bat > kan and kt > bat2, f"(a) battery-reactive {bat:.3f} vs Kansal {kan:.3f}; (b) Kansal text {kt:.3f} vs battery-reactive {bat2:.3f}")
    verdict("H11", "The best manager depends on the regime (a and b)", per)
    per = {}
    for k, j in di.items():
        h = j["H12"]
        sp = [max(h[f"{c}h_{r}"] for r in ("mean", "update", "psi")) - min(h[f"{c}h_{r}"] for r in ("mean", "update", "psi")) for c in (2, 24)]
        per[k] = (max(sp) >= 0.10, f"spread of downtime across readings: 2 h {sp[0]:.3f}, 24 h {sp[1]:.3f}")
    verdict("H12", "RLMan at 60 s, ratio 0.6: readings of line 8 differ by >= 10 pp in downtime at 2 h or 24 h", per)
    nonclair = ["LT-ENO", "FHC plain", "FHC fig6 estimate", "FHC fig6 use", "FHC calibrated", "Kansal text EWMA", "LQ-Tracker", "RLMan R3", "Reactive"]
    per = {}
    for k, j in se.items():
        s = j["seasonal"]
        best = max(nonclair, key=lambda m: float(s[m]["duty_day_min"]))
        top = max(float(s[m]["duty_day_min"]) for m in nonclair)
        per[k] = (float(s["FHC plain"]["duty_day_min"]) >= top - 1e-9, f"best worst-day: {best} ({top:.3f}); FHC plain {float(s['FHC plain']['duty_day_min']):.3f}")
    verdict("H13", "FHC (plain) has the highest minimum daily duty of non-clairvoyant managers", per)
    per = {}
    for k, j in se.items():
        s = j["seasonal"]
        topadj = max(float(s[m]["duty_adj"]) for m in nonclair)
        kt = s["Kansal text EWMA"]
        ok = float(kt["duty_adj"]) >= topadj - 1e-9 and float(kt["duty_day_min"]) < 0.5 * float(s["FHC plain"]["duty_day_min"])
        per[k] = (ok, f"Kansal duty_adj {float(kt['duty_adj']):.3f} (top {topadj:.3f}); worst day {float(kt['duty_day_min']):.3f} vs FHC {float(s['FHC plain']['duty_day_min']):.3f}")
    verdict("H14", "Kansal (text, EWMA) has the highest energy-adjusted duty, and its worst day is below half of FHC's", per)
    per = {}
    for k, j in se.items():
        x = j["seasonal"]["LT-ENO"]
        per[k] = (float(x["frac_bound"]) < 0.75 and float(x["wasted"]) >= 0.10, f"fraction {float(x['frac_bound']):.3f}, wasted {float(x['wasted']):.3f}")
    verdict("H15", "LT-ENO: < 75% of the free bound and wastes >= 10%", per)
    per = {}
    for k, j in se.items():
        s = j["seasonal"]
        a, b = float(s["FHC fig6 estimate"]["duty_day_min"]), float(s["FHC plain"]["duty_day_min"])
        per[k] = (a <= b + 0.005, f"fig6 {a:.3f} vs plain {b:.3f}")
    verdict("H16", "Fig. 6 scaling does not raise FHC's worst day (by more than 0.005)", per)
    comp = {k: v["completeness"] for k, v in S.items()}
    print(f"# SENSITIVITY verdicts (post hoc, not the registered result): results from {d}; excluded traces: {', '.join(sorted(excl)) or 'none'}\n")
    print(f"Diurnal traces: {', '.join(di) or '-'}; seasonal traces: {', '.join(se) or '-'}.\n\nCompleteness: {comp}\n")
    print("| H | Hypothesis (short) | Verdict | Measured | Failing traces |\n|---|---|---|---|---|")
    for h, t, v, m, f in V:
        print(f"| {h} | {t} | {v} | {m} | {f} |")


if __name__ == "__main__":
    main()
