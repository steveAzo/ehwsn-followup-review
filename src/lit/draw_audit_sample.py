"""Draw the RQ3 audit sample (docs/PART1_PROTOCOL.md, Section 4 and change 2) and build the audit kit.

Frame: included, F3 = method, F1 in AUDIT_SECTIONS. Strata: F1 x year band. Proportional allocation of N = 100 by
largest remainder; within each stratum a full seeded order is kept so replacements follow the rule in change 2.
Outputs (papers/audit/):
  audit_order.csv        every frame paper with its stratum, seeded rank, and whether it is in the sample
  audit_sheet.csv        the 100 sampled papers with blank fields A1-A10 for coder 1
  coder2_audit.csv       blind 20% (20 papers) with blank fields for coder 2
  MISSING_FULLTEXT.md    sampled papers without full text, with the file name to save under
Usage (from Paper6): python -I src/lit/draw_audit_sample.py
"""
import csv
import os
import re
import sys

import numpy as np
import pandas as pd

SEED = 2026112302
N = 100
AUDIT_SECTIONS = ["S4.2", "S4.3", "S5.2", "S5.3", "S5.4", "N-learning"]
FIELDS = ["A1 harvest model", "A2 harvest source(s)", "A3 evaluation length", "A4 storage model", "A5 baselines",
          "A6 metrics defined (y/n per metric)", "A7 tuned on reported data", "A8 code / data available",
          "A9 implementable as written", "A10 sites or traces", "notes"]


def band(y):
    y = int(y)
    return "2018-2020" if y <= 2020 else "2021-2023" if y <= 2023 else "2024-2026"


def fname(r, corpus):
    c = corpus.get(r["id"])
    if c is None:
        return f"{r['year']}_X_{r['id']}.pdf"
    sur = re.sub(r"[^A-Za-z]", "", (c["authors"].split(";")[0].strip().split(" ") or ["X"])[-1]) or "X"
    words = "_".join(re.findall(r"[A-Za-z0-9]+", c["title"] or "")[:6])
    return f"{c['year']}_{sur}_{words}_{r['id']}.pdf"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = pd.read_csv("papers/screen/screening_sheet.csv", dtype=str, keep_default_na=False)
    corpus = {r["id"]: r for r in csv.DictReader(open("papers/corpus.csv", encoding="utf-8"))}
    f = a[(a["decision (include/exclude)"].str.strip().str.lower() == "include") & (a["F3 contribution type"].str.strip() == "method")
          & (a["F1 section"].str.strip().isin(AUDIT_SECTIONS))].copy()
    f["stratum"] = f["F1 section"].str.strip() + " | " + f["year"].map(band)
    f = f.sort_values("n", key=lambda s: s.astype(int))
    rng = np.random.default_rng(SEED)
    f["rank"] = 0
    for s, g in f.groupby("stratum", sort=True):
        f.loc[g.index, "rank"] = rng.permutation(len(g)) + 1
    sizes = f.groupby("stratum").size()
    quota = sizes / sizes.sum() * N
    alloc = np.floor(quota).astype(int)
    for s in (quota - alloc).sort_values(ascending=False).index[: N - alloc.sum()]:
        alloc[s] += 1
    f["sampled"] = [r["rank"] <= alloc[r["stratum"]] for _, r in f.iterrows()]
    os.makedirs("papers/audit", exist_ok=True)
    f[["n", "id", "year", "F1 section", "stratum", "rank", "sampled", "full_text", "title"]].sort_values(["stratum", "rank"]).to_csv(
        "papers/audit/audit_order.csv", index=False)
    s = f[f.sampled].sort_values("n", key=lambda x: x.astype(int))
    have = {os.path.basename(p)[:-4].rsplit("_", 1)[-1] for p in os.listdir("papers/pdf") if p.endswith(".pdf") for p in [p]}
    s["full_text_now"] = ["yes" if (r["id"] in have) else "no" for _, r in s.iterrows()]
    out = s[["n", "id", "year", "F1 section", "title"]].copy()
    for c in FIELDS:
        out[c] = ""
    out.to_csv("papers/audit/audit_sheet.csv", index=False)
    c2 = out.sample(n=round(0.2 * N), random_state=SEED % (2**32)).sort_values("n", key=lambda x: x.astype(int))
    c2.to_csv("papers/audit/coder2_audit.csv", index=False)
    miss = s[s.full_text_now == "no"]
    with open("papers/audit/MISSING_FULLTEXT.md", "w", encoding="utf-8") as fh:
        fh.write(f"# Full texts needed for the audit sample ({len(miss)} papers)\n\nThe audit sample is random (docs/PART1_PROTOCOL.md, change 2), so these cannot be skipped; "
                 "if one cannot be obtained, tell the assistant and it will be replaced by the next paper in its stratum, as the protocol says. "
                 "Save each PDF into `Paper6/papers/pdf/` under the name in the Save as column.\n\n| # | Save as | Year | Title | Link |\n|---|---|---|---|---|\n")
        for i, (_, r) in enumerate(miss.iterrows(), 1):
            c = corpus.get(r["id"], {})
            link = f"https://doi.org/{c.get('doi')}" if c.get("doi") else f"https://openalex.org/{r['id']}"
            fh.write(f"| {i} | {fname(r, corpus)} | {r['year']} | {r['title'].replace('|', '/')} | {link} |\n")
    print("frame", len(f), "sample", len(s), "coder-2", len(c2), "missing full text", len(miss))
    print(pd.crosstab(s["F1 section"], s["year"].map(band), margins=True))


if __name__ == "__main__":
    main()
