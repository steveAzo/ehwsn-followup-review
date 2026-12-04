"""Appendix tables for the Paper 6 manuscript.

tab_queries_body.tex   search report: every corpus query with its OpenAlex match count, records retrieved, and records included
tab_reviews_body.tex   the 40 most-cited included reviews since 2018
tab_auditpapers_body.tex  the 100 audited papers with their main codes
Usage (from Paper6): python -I src/paper/make_appendix.py
"""
import csv
import json
import re
import sys

import pandas as pd

D = "draft"
SECTION = {"S3": "Sources, harvesters", "S4.1": "Storage", "S4.2": "Prediction", "S4.3": "Power management",
           "S5.1": "PHY", "S5.2": "MAC", "S5.3": "Routing, clustering", "S5.4": "Cross-layer",
           "S5.5": "Simulation, traces", "S6": "Performance models", "S7": "Applications",
           "N-batteryfree": "Battery-free", "N-learning": "Learning-based control",
           "N-WPT/UAV": "Wireless charging, UAV", "N-LPWAN": "LPWAN", "N-other": "Other"}


def tex(s):
    return re.sub(r"([&%$#_])", r"\\\1", str(s))


def queries():
    totals = {}
    for log in ("topics_log", "surveys_log"):
        for q, n in re.findall(r"### (.*?)  \(total (\d+)\)", open(f"papers/search/{log}.txt", encoding="utf-8").read()):
            totals[q] = int(n)
    files = [("surveys", "Reviews"), ("topics", "Topics"), ("eval_angle", "Evaluation"), ("eval_angle2", "Evaluation")]
    corpus = {r["id"]: r for r in csv.DictReader(open("papers/corpus_all.csv", encoding="utf-8"))}
    scr = pd.read_csv("papers/screen/screening_final_all.csv", dtype=str, keep_default_na=False)
    inc = set(scr[scr["decision (include/exclude)"] == "include"].id)
    rows, k = [], 0
    for f, grp in files:
        hits = {}
        for line in open(f"papers/search/{f}.jsonl", encoding="utf-8"):
            r = json.loads(line)
            hits.setdefault(r["q"], []).append(r["id"].rsplit("/", 1)[-1])
        for q, ids in hits.items():
            k += 1
            rows.append(f"{k} & {tex(q)} & {grp} & {totals[q]:,} & {len(ids)} & {sum(i in inc for i in ids)} \\\\" if q in totals
                        else f"{k} & {tex(q)} & {grp} & -- & {len(ids)} & {sum(i in inc for i in ids)} \\\\")
    open(f"{D}/tab_queries_body.tex", "w", encoding="utf-8").write("\n".join(rows) + "\n")
    print("queries", k)


def reviews():
    keys = {r["id"]: r["key"] for r in csv.DictReader(open(f"{D}/oa_keys.csv", encoding="utf-8"))}
    corpus = {r["id"]: r for r in csv.DictReader(open("papers/corpus_all.csv", encoding="utf-8"))}
    scr = list(csv.DictReader(open("papers/screen/screening_final_all.csv", encoding="utf-8")))
    rv = [r for r in scr if r["decision (include/exclude)"] == "include" and r["F3 contribution type"] == "survey"]
    rv.sort(key=lambda r: -int(corpus[r["id"]]["cites"] or 0))
    out = []
    for r in rv[:40]:
        c = corpus[r["id"]]
        title = c["title"]
        title = title if len(title) <= 78 else title[:75].rsplit(" ", 1)[0] + "\\ldots"
        out.append(f"\\cite{{{keys[r['id']]}}} & {r['year']} & {tex(title).replace(chr(92) + 'ldots', '')}{'' if len(c['title']) <= 78 else chr(92) + 'ldots'} & "
                   f"{SECTION.get(r['F1 section'], r['F1 section'])} & {'yes' if c['cites_anchor'] == '1' else 'no'} & {int(c['cites']):,} \\\\")
    open(f"{D}/tab_reviews_body.tex", "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("reviews", len(out), "of", len(rv))


def audit_papers():
    keys = {r["id"]: r["key"] for r in csv.DictReader(open(f"{D}/oa_keys.csv", encoding="utf-8"))}
    a = pd.read_csv("papers/audit/audit_final.csv", dtype=str, keep_default_na=False)
    a["n"] = a.n.astype(int)
    a = a.sort_values(["F1 section", "year", "n"])
    hm = {"constant": "const.", "iid_random": "i.i.d.", "stochastic_memory": "stoch.", "trace_public": "public trace",
          "trace_own": "own trace", "hardware": "hardware", "analytical": "analytical", "none": "none", "not_stated": "n.s."}
    bl = {"none": "none", "own_only": "own only", "not_stated": "n.s.", "independent": "indep.", "independent_published_params": "indep., pub. param."}
    out = []
    for _, r in a.iterrows():
        if not r["A1 harvest model"]:
            out.append(f"\\cite{{{keys[r['id']]}}} & {r['year']} & {SECTION[r['F1 section']]} & \\multicolumn{{5}}{{l}}{{awaiting the correct full text}} \\\\")
            continue
        h = "; ".join(hm.get(x.strip(), x.strip()) for x in r["A1 harvest model"].split(";"))
        st = "leak" if "leakage" in r["A4 storage model"] else ("finite" if "finite" in r["A4 storage model"] else "unbounded or n.s.")
        b = bl.get(r["A5 baselines"].strip(), tex(r["A5 baselines"]))
        code = "yes" if re.search(r"code yes", r["A8 code / data available"]) else "no"
        imp = {"yes": "yes", "yes_with_assumptions": "assumptions", "no": "no"}.get(r["A9 implementable as written"].strip(), tex(r["A9 implementable as written"]))
        sites = tex(r["A10 sites or traces"]).replace("not\\_stated", "n.s.")
        out.append(f"\\cite{{{keys[r['id']]}}} & {r['year']} & {SECTION[r['F1 section']]} & {h} & {sites} & {st} & {b} & {code} & {imp} \\\\")
    open(f"{D}/tab_auditpapers_body.tex", "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("audit papers", len(out))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    queries()
    reviews()
    audit_papers()
