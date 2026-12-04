"""Write papers/MANUAL_DOWNLOAD.md: relevant records with no open PDF, ranked so the user fetches the important ones first.

Tier A (needed for the review): surveys/reviews since 2018; papers with >= 50 citations; papers in core venues
          with >= 10 citations; papers that cite the 2018 review and have >= 20 citations.
Tier B (useful): other papers that cite the 2018 review with >= 5 citations, or core-venue papers.
Everything else is covered by its abstract for the mapping stage and is not listed.
Usage (from Paper6/papers): python -I ../src/lit/build_manual_list.py
"""
import csv
import os
import re

CORE = r"communications surveys|internet of things journal|transactions on mobile computing|transactions on sensor networks|" \
       r"sensys|ipsn|mobisys|mobicom|asplos|ewsn|selected areas in communications|transactions on wireless communications|" \
       r"transactions on communications|transactions on green communications|network and computer applications|computer networks|" \
       r"ad hoc networks|computer communications|transactions on networking|infocom|computing surveys|sensors journal|" \
       r"renewable and sustainable energy reviews|applied energy|nano energy|transactions on industrial|proceedings of the ieee"


def main():
    rows = [r for r in csv.DictReader(open("corpus.csv", encoding="utf-8")) if r["relevant"] == "1"]
    have = set()
    if os.path.exists("fetch_log.tsv"):
        have = {p.split("\t")[0] for p in open("fetch_log.tsv", encoding="utf-8") if "\tok\t" in p}
    tiers = {"A": [], "B": []}
    for r in rows:
        if r["id"] in have:
            continue
        c, core = int(r["cites"] or 0), bool(re.search(CORE, (r["venue"] or "").lower()))
        anchor, survey = r["cites_anchor"] == "1", r["survey"] == "1"
        if survey or c >= 50 or (core and c >= 10) or (anchor and c >= 20):
            tiers["A"].append(r)
        elif (anchor and c >= 5) or core:
            tiers["B"].append(r)
    with open("MANUAL_DOWNLOAD.md", "w", encoding="utf-8") as fh:
        fh.write("# Papers to download manually (Paper 6)\n\n")
        fh.write("These have no open-access copy. Save each PDF into `Paper6/papers/pdf/` under the file name in the first column "
                 "(the name ends in the OpenAlex id, which is how the scripts match it). Tier A first; Tier B only if time allows. "
                 "Other closed papers are covered by their abstracts at the mapping stage.\n\n")
        for t, label in (("A", "Tier A: needed for the review"), ("B", "Tier B: useful")):
            lst = sorted(tiers[t], key=lambda r: (-int(r["survey"]), -int(r["cites"] or 0)))
            fh.write(f"## {label} ({len(lst)} papers)\n\n| # | Save as | Year | Cites | Title | Venue | Link |\n|---|---|---|---|---|---|---|\n")
            for i, r in enumerate(lst, 1):
                sur = re.sub(r"[^A-Za-z]", "", (r["authors"].split(";")[0].strip().split(" ") or ["X"])[-1]) or "X"
                words = "_".join(re.findall(r"[A-Za-z0-9]+", r["title"] or "")[:6])
                name = f"{r['year']}_{sur}_{words}_{r['id']}.pdf"
                link = f"https://doi.org/{r['doi']}" if r["doi"] else f"https://openalex.org/{r['id']}"
                title = (r["title"] or "").replace("|", "/")
                fh.write(f"| {i} | {name} | {r['year']} | {r['cites']} | {title} | {(r['venue'] or '').replace('|', '/')} | {link} |\n")
            fh.write("\n")
    print("Tier A", len(tiers["A"]), "Tier B", len(tiers["B"]))


if __name__ == "__main__":
    main()
