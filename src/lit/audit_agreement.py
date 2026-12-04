"""Audit coding reliability (RQ3): coder 1 (papers/audit/audit_sheet.csv) against coder 2's blind 20-paper subset
(papers/audit/coder2_audit.csv). Fields as in papers/audit/CODING_GUIDE.md.

Single-label fields (A5, A7, A9, A8 code part, A8 data part, A10 binned 0 / 1 / 2+): exact agreement and Cohen's kappa.
Multi-label fields (A1, A2, A4): exact set agreement, mean Jaccard overlap, and per-label kappa for labels used at
least twice. A3 (duration as stated): exact agreement after normalising spaces. A6 (metrics): agreement on whether
every listed metric is defined. Bootstrap 95% CIs for kappa (5,000 resamples, seed 20261125).
Usage (from Paper6): python -I src/lit/audit_agreement.py > results/audit_agreement.txt
"""
import re
import sys

import numpy as np
import pandas as pd

SINGLE = ["A5 baselines", "A7 tuned on reported data", "A9 implementable as written"]
MULTI = ["A1 harvest model", "A2 harvest source(s)", "A4 storage model"]


def kappa(x, y):
    x, y = np.asarray(x), np.asarray(y)
    cats = sorted(set(x) | set(y))
    po = np.mean(x == y)
    pe = sum(np.mean(x == c) * np.mean(y == c) for c in cats)
    return (po - pe) / (1 - pe) if pe < 1 else np.nan


def ci(x, y, rng):
    ks = []
    for _ in range(5000):
        i = rng.integers(0, len(x), len(x))
        ks.append(kappa(np.asarray(x)[i], np.asarray(y)[i]))
    return np.nanpercentile(ks, [2.5, 97.5])


def labels(v):
    return frozenset(t.strip() for t in str(v).split(";") if t.strip())


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = pd.read_csv("papers/audit/audit_sheet.csv", dtype=str, keep_default_na=False)
    b = pd.read_csv("papers/audit/coder2_audit.csv", dtype=str, keep_default_na=False)
    m = b.merge(a, on="n", suffixes=("_2", "_1"))
    assert (m.id_1 == m.id_2).all()
    rng = np.random.default_rng(20261125)
    rows = []

    def single(name, x, y):
        k = kappa(x, y)
        lo, hi = ci(x, y, rng)
        rows.append(dict(field=name, n=len(x), agreement=np.mean(np.asarray(x) == np.asarray(y)), kappa=k, ci_low=lo, ci_high=hi))

    for f in SINGLE:
        single(f, m[f + "_1"].str.strip(), m[f + "_2"].str.strip())
    c1 = m["A8 code / data available_1"].str.extract(r"code (\w+)")[0]
    c2 = m["A8 code / data available_2"].str.extract(r"code (\w+)")[0]
    single("A8 code part", c1, c2)
    d1 = m["A8 code / data available_1"].str.extract(r"data (\w+)")[0]
    d2 = m["A8 code / data available_2"].str.extract(r"data (\w+)")[0]
    single("A8 data part", d1, d2)

    def bin10(v):
        v = str(v).strip()
        return "not_stated" if not v.isdigit() else ("0" if v == "0" else "1" if v == "1" else "2+")
    single("A10 sites (0/1/2+)", m["A10 sites or traces_1"].map(bin10), m["A10 sites or traces_2"].map(bin10))
    for f in MULTI:
        s1, s2 = m[f + "_1"].map(labels), m[f + "_2"].map(labels)
        exact = np.mean([x == y for x, y in zip(s1, s2)])
        jac = np.mean([len(x & y) / len(x | y) if (x | y) else 1.0 for x, y in zip(s1, s2)])
        rows.append(dict(field=f + " (exact set)", n=len(m), agreement=exact, kappa=np.nan, ci_low=np.nan, ci_high=np.nan, jaccard=jac))
        used = pd.Series([l for s in list(s1) + list(s2) for l in s]).value_counts()
        for lab in used[used >= 2].index:
            single(f"{f.split(' ')[0]} label {lab}", [lab in x for x in s1], [lab in y for y in s2])
    norm = lambda v: re.sub(r"\s+", " ", str(v).strip().lower())  # noqa: E731
    rows.append(dict(field="A3 duration (exact)", n=len(m), agreement=np.mean([norm(x) == norm(y) for x, y in zip(m["A3 evaluation length_1"], m["A3 evaluation length_2"])]),
                     kappa=np.nan, ci_low=np.nan, ci_high=np.nan))
    alldef = lambda v: all("(y)" in t for t in str(v).split(";") if t.strip())  # noqa: E731
    single("A6 all metrics defined", m["A6 metrics defined (y/n per metric)_1"].map(alldef), m["A6 metrics defined (y/n per metric)_2"].map(alldef))
    out = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    print(f"Audit reliability, blind subset n = {len(m)}\n")
    print(out.round(3).to_string(index=False))
    out.to_csv("results/audit_agreement.csv", index=False)


if __name__ == "__main__":
    main()
