"""Stage 2 screening reliability: coder 1 (papers/screen/screening_sheet.csv) against coder 2's blind 15% sample
(papers/screen/coder2_sample.csv). Reports raw agreement, Cohen's kappa with a bootstrap 95% CI (5,000 resamples,
seed 20261123), PABAK, Gwet's AC1, and exclusion-code agreement where both excluded.
Usage (from Paper6): python -I src/lit/screen_agreement.py > results/screen_agreement.txt
"""
import sys

import numpy as np
import pandas as pd

D, X = "decision (include/exclude)", "exclusion code (E1-E5)"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    # optional paths (streams 3 and 4): coder-1 sheet, coder-2 sample
    p1, p2 = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("papers/screen/screening_sheet.csv", "papers/screen/coder2_sample.csv")
    a = pd.read_csv(p1, dtype=str, keep_default_na=False)
    b = pd.read_csv(p2, dtype=str, keep_default_na=False)
    m = b.merge(a, on="n", suffixes=("_2", "_1"))
    assert (m.id_1 == m.id_2).all(), "sample ids do not match the screening sheet"
    d1 = m[D + "_1"].str.strip().str.lower()
    d2 = m[D + "_2"].str.strip().str.lower()
    print(pd.crosstab(d1.rename("coder 1"), d2.rename("coder 2")))
    A, B = (d1 == "include").to_numpy(), (d2 == "include").to_numpy()

    def stats(A, B):
        po = (A == B).mean()
        p1, p2 = A.mean(), B.mean()
        pe = p1 * p2 + (1 - p1) * (1 - p2)
        pi = (p1 + p2) / 2
        pg = 2 * pi * (1 - pi)
        return po, (po - pe) / (1 - pe) if pe < 1 else np.nan, 2 * po - 1, (po - pg) / (1 - pg) if pg < 1 else np.nan

    po, k, pabak, ac1 = stats(A, B)
    rng = np.random.default_rng(20261123)
    ks = [stats(A[i], B[i])[1] for i in (rng.integers(0, len(A), len(A)) for _ in range(5000))]
    lo, hi = np.nanpercentile(ks, [2.5, 97.5])
    print(f"\nn {len(m)}; agreement {po:.3f}; Cohen's kappa {k:.3f} (95% bootstrap CI {lo:.2f}-{hi:.2f}); PABAK {pabak:.3f}; Gwet's AC1 {ac1:.3f}")
    both = m[(d1 == "exclude") & (d2 == "exclude")]
    same = (both[X + "_1"].str.strip() == both[X + "_2"].str.strip()).sum()
    print(f"both excluded: {len(both)}; same exclusion code: {same}")
    print("\ndisagreements (n):", m[d1 != d2]["n"].tolist())


if __name__ == "__main__":
    main()
