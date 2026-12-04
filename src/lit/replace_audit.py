"""Replace audit-sample papers whose full text cannot be obtained (protocol change 2 replacement rule).

For each n given: take the next unsampled, still-included paper in the same stratum's seeded order. A candidate is
skipped only if it is listed with --unobtainable (known access barrier, e.g. the same publisher's book chapters);
lacking an open copy is NOT a reason to skip, since that would bias the sample toward open-access papers. Missing
full texts of chosen replacements go to the first author's download list. Every step is appended to papers/audit/replacement_log.csv. Coder 2's subset is updated too.
Usage (from Paper6): python -I src/lit/replace_audit.py <n> [<n> ...] --reason "text" [--unobtainable n,n,...]
"""
import csv
import datetime
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draw_audit_sample import fname  # noqa: E402
from fetch_corpus import candidates, try_pdf  # noqa: E402
from retry_corpus import oa_locations, pmc_pdf, s2_pdf  # noqa: E402

D = "decision (include/exclude)"


def have_text():
    return {p[:-4].rsplit("_", 1)[-1] for p in os.listdir("papers/pdf") if p.endswith(".pdf")} | \
           {p[:-4].rsplit("_", 1)[-1] for p in os.listdir("papers/txt") if p.endswith(".txt")}


def try_fetch(pid, corpus, row):
    c = corpus.get(pid)
    if not c or not c.get("doi"):
        return False
    path = "papers/pdf/" + fname(row, corpus)
    urls = list(dict.fromkeys(([c["oa_pdf"]] if c["oa_pdf"] else []) + candidates(c) + pmc_pdf(c["doi"]) + s2_pdf(c["doi"]) + oa_locations(pid)))
    return any("mdpi.com" not in u and try_pdf(u, path) for u in urls)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    reason = args[args.index("--reason") + 1] if "--reason" in args else "full text could not be obtained"
    unob = set(args[args.index("--unobtainable") + 1].split(",")) if "--unobtainable" in args else set()
    targets = [a for a in args if a.isdigit()]
    corpus = {r["id"]: r for r in csv.DictReader(open("papers/corpus.csv", encoding="utf-8"))}
    final = pd.read_csv("papers/screen/screening_final.csv", dtype=str, keep_default_na=False)
    incl = set(final[final[D].str.strip().str.lower() == "include"].n)
    order = pd.read_csv("papers/audit/audit_order.csv", dtype=str, keep_default_na=False)
    sheet = pd.read_csv("papers/audit/audit_sheet.csv", dtype=str, keep_default_na=False)
    c2 = pd.read_csv("papers/audit/coder2_audit.csv", dtype=str, keep_default_na=False)
    log = []
    today = datetime.date.today().isoformat()
    for n in targets:
        st = order[order.n == n].stratum.iloc[0]
        order.loc[order.n == n, "sampled"] = "replaced"
        log.append([today, n, "removed", st, reason])
        cand = order[(order.stratum == st) & (order.sampled == "False") & (order.n.isin(incl))].copy()
        cand["rank"] = cand["rank"].astype(int)
        new = None
        for _, cnd in cand.sort_values("rank").iterrows():
            row = final[final.n == cnd.n].iloc[0]
            if cnd.n not in unob:
                if row.id not in have_text():
                    try_fetch(row.id, corpus, row)  # opportunistic; otherwise the first author fetches it
                new = cnd
                break
            order.loc[order.n == cnd.n, "sampled"] = "skipped"
            log.append([today, cnd.n, "skipped", st, "listed as unobtainable"])
        if new is None:
            log.append([today, n, "no replacement", st, "stratum exhausted"])
            continue
        row = final[final.n == new.n].iloc[0]
        order.loc[order.n == new.n, "sampled"] = "True"
        vals = [new.n, row.id, row.year, row["F1 section"], row.title]
        sheet.loc[sheet.n == n, ["n", "id", "year", "F1 section", "title"]] = vals
        if n in set(c2.n):
            c2.loc[c2.n == n, ["n", "id", "year", "F1 section", "title"]] = vals
        log.append([today, new.n, "added", st, f"replaces n {n} (seeded rank {new['rank']})"])
        print(f"n {n} -> n {new.n} ({st}, rank {new['rank']}){' [also in coder 2 subset]' if n in set(c2.n) else ''}")
    sheet.sort_values("n", key=lambda s: s.astype(int)).to_csv("papers/audit/audit_sheet.csv", index=False)
    c2.sort_values("n", key=lambda s: s.astype(int)).to_csv("papers/audit/coder2_audit.csv", index=False)
    order.to_csv("papers/audit/audit_order.csv", index=False)
    new_file = not os.path.exists("papers/audit/replacement_log.csv")
    with open("papers/audit/replacement_log.csv", "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new_file:
            w.writerow(["date", "n", "action", "stratum", "reason"])
            w.writerow(["2026-11-23", "55", "removed", "S5.3 | 2018-2020", "excluded at adjudication (protocol change 3)"])
            w.writerow(["2026-11-23", "307", "added", "S5.3 | 2018-2020", "replaces n 55 (seeded rank 16)"])
        w.writerows(log)


if __name__ == "__main__":
    main()
