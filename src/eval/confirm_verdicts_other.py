"""Verdicts for the hypotheses whose wording covers every confirmation trace, combining outdoor (results/confirm) and
indoor/thermal (results/confirm_other) traces, under hypotheses/DEVIATIONS.md: H1, H4 (leakage part), H5, H7, H8, H10.
Written before any indoor or thermal outcome was computed; the frozen confirm_verdicts.py is not changed.
Usage (from Paper6): python -I src/eval/confirm_verdicts_other.py > results/CONFIRMATION_ALL_TRACES.md
"""
import glob
import json
import sys

import pandas as pd


def load():
    S = {}
    for f in sorted(glob.glob("results/confirm/*.json")):
        j = json.load(open(f))
        if "grid" in j:
            S["outdoor:" + j["site"]] = j
    for f in sorted(glob.glob("results/confirm_other/*.json")):
        j = json.load(open(f))
        if "grid" in j:
            S[f"{j['kind']}:{j['name']}"] = j
    return S


def g(j):
    x = pd.DataFrame(j["grid"])
    for c in ("ratio", "cap_h", "leak", "duty_mean", "downtime", "bound_free"):
        x[c] = pd.to_numeric(x[c], errors="coerce")
    return x


def pick(x, ratio, cap, leak, manager, predictor=None):
    y = x[(x.ratio == ratio) & (x.cap_h == cap) & (x.leak == leak) & (x.manager == manager)]
    return (y[y.predictor == predictor] if predictor else y).iloc[0]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    S = load()
    rows = []

    def add(h, text, per):
        fails = [k for k, v in per.items() if not v[0]]
        rows.append((h, text, "supported" if per and not fails else "not supported", len(per), ", ".join(fails) or "-",
                     "; ".join(f"{k}: {v[1]}" for k, v in per.items())))

    base = ["last", "yesterday", "ewma", "rf_learn", "gbt_learn", "mlp_learn"]
    wd = {k: min(base + ["wcma", "pro_energy"], key=lambda p: j["H1"][p]["nmae"]) for k, j in S.items()}
    wt = {k: min(base + ["wcma_tuned", "pro_energy_tuned"], key=lambda p: j["H1"][p]["nmae"]) for k, j in S.items()}
    ok = len(set(wd.values())) > 1 and len(set(wt.values())) > 1
    rows.append(("H1", "No single predictor has the lowest one-step nMAE on every trace", "supported" if ok else "not supported", len(S),
                 "-" if ok else "same winner everywhere",
                 f"winners, defaults: {pd.Series(wd).value_counts().to_dict()}; tuned: {pd.Series(wt).value_counts().to_dict()}"))
    per = {}
    for k, j in S.items():
        x = g(j)
        a, b = pick(x, 0.3, 72, 0.01, "reactive").duty_mean, pick(x, 0.3, 72, 0.01, "kansal", "ewma").duty_mean
        per[k] = (a < b, f"reactive {a:.3f} vs Kansal {b:.3f}")
    add("H4 (leakage part)", "Ratio 0.3, 72 h, 1% leakage: reactive duty below Kansal (EWMA)", per)
    per = {}
    for k, j in S.items():
        x = g(j)
        m = 0
        for _, y in x[x.predictor == "ewma"].groupby(["ratio", "cap_h", "leak"]):
            a, b = y[y.manager == "kansal"].duty_mean.iloc[0], y[y.manager == "kansal_text"].duty_mean.iloc[0]
            m = max(m, abs(a - b) / max(min(a, b), 1e-9))
        per[k] = (m >= 0.05, f"{m:.3f}")
    add("H5", "Readings of Kansal's Algorithm 1 differ by >= 5% in some setting", per)
    per = {}
    for k, j in S.items():
        x = g(j)
        cls = min(("ewma", "mean4"), key=lambda p: j["dayahead_nmae"][p])
        lrn = min(("rf_learn", "gbt_learn", "mlp_learn"), key=lambda p: j["dayahead_nmae"][p])
        dt = du = 0
        for _, y in x[(x.manager == "kansal") & (x.cap_h >= 8)].groupby(["ratio", "cap_h", "leak"]):
            a, b = y[y.predictor == cls].iloc[0], y[y.predictor == lrn].iloc[0]
            dt, du = max(dt, abs(b.downtime - a.downtime)), max(du, abs(b.duty_mean - a.duty_mean) / max(a.duty_mean, 1e-9))
        per[k] = (dt < 0.01 and du < 0.05, f"{lrn} vs {cls}: dt {dt:.4f}, duty {du:.3f}")
    add("H7", "Learning vs classic day-ahead in Kansal (>= 8 h): downtime < 1 pp, duty < 5%", per)
    per = {}
    for k, j in S.items():
        if not k.startswith("indoor:"):
            continue
        best = min(v["nmae"] for v in j["H1"].values())
        last = j["H1"]["last"]["nmae"]
        per[k] = (last <= 1.10 * best, f"last {last:.3f}, best {best:.3f}")
    add("H8", "Indoor: last-slot persistence within 10% of the best predictor's nMAE", per)
    per = {}
    for k, j in S.items():
        y = pick(g(j), 0.3, 72, 0.01, "lqtracker")
        per[k] = (y.duty_mean / y.bound_free < 0.5, f"{y.duty_mean / y.bound_free:.3f}")
    add("H10", "LQ-Tracker, ratio 0.3, 72 h, 1% leakage: < 50% of the free bound", per)
    print(f"# Confirmation verdicts over all traces ({len(S)} traces: {', '.join(S)})\n")
    print("| H | Hypothesis (short) | Verdict | Traces | Failing traces | Measured |\n|---|---|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(str(c) for c in r) + " |")


if __name__ == "__main__":
    main()
