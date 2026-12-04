"""RQ3 evidence audit: tables from papers/audit/audit_final.csv (coded papers only).
Proportions with Wilson 95% intervals; trend by year band (2018-2020, 2021-2023, 2024-2026).
Usage (from Paper6): python -I src/lit/audit_tables.py > results/audit_tables.md
"""
import re
import sys

import numpy as np
import pandas as pd


def wilson(k, n, z=1.96):
    if n == 0:
        return np.nan, np.nan
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def labels(v):
    return {t.strip() for t in str(v).split(";") if t.strip()}


def days(v):
    v = str(v).strip().lower()
    m = re.match(r"([\d.,]+)\s*(s|sec\w*|min\w*|h|hours?|days?|weeks?|months?|years?|rounds?|slots?)", v)
    if not m:
        return np.nan
    x = float(m.group(1).replace(",", ""))
    u = m.group(2)
    f = {"s": 1 / 86400, "m": 1 / 1440, "h": 1 / 24, "d": 1, "w": 7, "y": 365}
    if u.startswith(("round", "slot")):
        return np.nan
    if u.startswith("mo"):
        return x * 30
    return x * f.get(u[0], np.nan)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = pd.read_csv("papers/audit/audit_final.csv", dtype=str, keep_default_na=False)
    a = a[a["A1 harvest model"].str.strip() != ""].copy()
    n = len(a)
    a["band"] = pd.cut(a.year.astype(int), [2017, 2020, 2023, 2026], labels=["2018-2020", "2021-2023", "2024-2026"])
    rows = []

    def add(group, item, mask):
        k = int(mask.sum())
        lo, hi = wilson(k, n)
        by = {b: f"{int(mask[a.band == b].sum())}/{int((a.band == b).sum())}" for b in a.band.cat.categories}
        rows.append(dict(group=group, item=item, k=k, n=n, pct=100 * k / n, ci=f"{100 * lo:.0f}-{100 * hi:.0f}", **by))

    A1, A2, A4 = a["A1 harvest model"].map(labels), a["A2 harvest source(s)"].map(labels), a["A4 storage model"].map(labels)
    real = A1.map(lambda s: bool(s & {"trace_public", "trace_own", "hardware"}))
    add("A1 harvest model", "real data (public or own trace, or hardware)", real)
    add("A1 harvest model", "public trace", A1.map(lambda s: "trace_public" in s))
    add("A1 harvest model", "synthetic only (constant, i.i.d., stochastic with memory)", A1.map(lambda s: bool(s) and s <= {"constant", "iid_random", "stochastic_memory"}))
    add("A1 harvest model", "i.i.d. random", A1.map(lambda s: "iid_random" in s))
    add("A1 harvest model", "harvesting not modelled or not stated", A1.map(lambda s: bool(s & {"none", "not_stated"})))
    for lab in ["outdoor_solar", "RF", "indoor_light", "vibration_kinetic", "thermal", "wind", "unspecified"]:
        add("A2 source", lab, A2.map(lambda s, lab=lab: lab in s))
    d = a["A3 evaluation length"].map(days)
    add("A3 evaluation length", "stated in time units", d.notna())
    add("A3 evaluation length", "1 day or less", d <= 1)
    add("A3 evaluation length", "30 days or more", d >= 30)
    add("A3 evaluation length", "1 year or more", d >= 365)
    add("A4 storage", "finite capacity", A4.map(lambda s: "finite_capacity" in s))
    add("A4 storage", "charge or discharge efficiency", A4.map(lambda s: "efficiency" in s))
    add("A4 storage", "leakage", A4.map(lambda s: "leakage" in s))
    add("A4 storage", "ideal/unbounded, not modelled, or not stated", A4.map(lambda s: bool(s & {"ideal_unbounded", "not_modelled", "not_stated"}) and "finite_capacity" not in s))
    b = a["A5 baselines"].str.strip()
    add("A5 baselines", "no baseline", b == "none")
    add("A5 baselines", "own methods only", b == "own_only")
    add("A5 baselines", "independent baseline", b.isin(["independent", "independent_published_params"]))
    add("A5 baselines", "independent, with its published parameters", b == "independent_published_params")
    m6 = a["A6 metrics defined (y/n per metric)"].map(lambda v: [t for t in str(v).split(";") if t.strip()])
    add("A6 metrics", "every metric defined", m6.map(lambda L: bool(L) and all("(y)" in t for t in L)))
    t7 = a["A7 tuned on reported data"].str.strip()
    add("A7 tuning", "tuned on the reported data", t7 == "yes")
    add("A7 tuning", "not stated", t7 == "not_stated")
    c8 = a["A8 code / data available"]
    add("A8 availability", "code available", c8.str.contains("code yes"))
    add("A8 availability", "data public or shared", c8.str.contains(r"data (public|shared)", regex=True))
    i9 = a["A9 implementable as written"].str.strip()
    add("A9 implementable", "yes, as written", i9 == "yes")
    add("A9 implementable", "only with assumptions", i9 == "yes_with_assumptions")
    add("A9 implementable", "no", i9 == "no")
    s10 = a["A10 sites or traces"].str.strip()
    add("A10 sites", "0 (synthetic only)", s10 == "0")
    add("A10 sites", "1", s10 == "1")
    add("A10 sites", "2 or more", s10.map(lambda v: v.isdigit() and int(v) >= 2))
    add("Combined", "real data AND independent baseline AND code available", real & b.isin(["independent", "independent_published_params"]) & c8.str.contains("code yes"))
    add("Combined", "real data AND finite storage AND independent baseline", real & A4.map(lambda s: "finite_capacity" in s) & b.isin(["independent", "independent_published_params"]))
    out = pd.DataFrame(rows)
    out.to_csv("results/audit_tables.csv", index=False)
    print(f"# RQ3 evidence audit (n = {n} coded papers; 95% Wilson intervals; counts by year band)\n")
    print("| Field | Item | k | % | 95% CI | 2018-2020 | 2021-2023 | 2024-2026 |\n|---|---|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['group']} | {r['item']} | {r['k']} | {r['pct']:.0f} | {r['ci']} | {r['2018-2020']} | {r['2021-2023']} | {r['2024-2026']} |")


if __name__ == "__main__":
    main()
