"""Known-item test of database coverage (revision 1, 2026-12-04).

Question: does using OpenAlex alone lose papers that other databases would find? Known items are the DOIs in the
reference lists of the reviews and surveys published from 2020 onward whose full texts were obtained (papers/pdf,
file names containing review, survey, or overview). The reference lists are read from the PDFs, not from OpenAlex, so
the test does not depend on OpenAlex's own citation data. Each DOI is looked up in OpenAlex; a DOI that OpenAlex
does not return is looked up in Crossref, which confirms that it exists and gives its year. Only items published from
2018 onward count. For the items OpenAlex holds, the script also reports how many the stream-3/4 boolean query reaches
and how many are in the review corpus.
Usage (from Paper6): python -I src/lit/known_item_check.py > results/known_item_check.md
"""
import csv
import glob
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oa_boolean_stream import QUERY  # noqa: E402

UA = {"User-Agent": "Paper6-litreview/0.1"}
DOI = re.compile(r"10\.\d{4,9}/[^\s\"<>\]\[,;]+", re.I)
CACHE = "papers/recall/known_items.json"


def get(url):
    for k in range(4):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(5 * (k + 1))
        except Exception:  # noqa: BLE001
            time.sleep(5 * (k + 1))
    raise RuntimeError(url)


def refs_dois(path):
    text = "".join(p.get_text() for p in pymupdf.open(path))
    text = re.sub(r"-\n", "-", text).replace("\n", " ")
    m = [x.start() for x in re.finditer(r"\b(References|REFERENCES|Bibliography)\b", text)]
    body = text[m[-1]:] if m else text[int(len(text) * 0.6):]
    out = set()
    for d in DOI.findall(body):
        d = d.rstrip(".)").lower()
        if len(d) > 9:
            out.add(d)
    return out


def oa_lookup(dois, extra=""):
    found = {}
    dois = sorted(dois)
    for i in range(0, len(dois), 40):
        chunk = dois[i:i + 40]
        filt = "doi:" + "|".join("https://doi.org/" + d for d in chunk) + extra
        url = "https://api.openalex.org/works?" + urllib.parse.urlencode(
            {"filter": filt, "per-page": 200, "select": "id,doi,publication_year", "mailto": "research-scoping@users.noreply.org"})
        r = get(url) or {"results": []}
        for w in r["results"]:
            if w.get("doi"):
                found[w["doi"].lower().replace("https://doi.org/", "")] = (w["id"].rsplit("/", 1)[-1], w["publication_year"])
        time.sleep(1.5)
    return found


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    pdfs = [p for p in sorted(glob.glob("papers/pdf/*.pdf"))
            if os.path.basename(p)[:4].isdigit() and int(os.path.basename(p)[:4]) >= 2020]
    is_rev = {os.path.basename(p): bool(re.search(r"review|survey|overview", os.path.basename(p), re.I)) for p in pdfs}
    c = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    if "per_pdf" not in c:
        c["per_pdf"] = {}
        for p in pdfs:
            try:
                c["per_pdf"][os.path.basename(p)] = sorted(refs_dois(p))
            except Exception:  # noqa: BLE001 (unreadable PDF)
                c["per_pdf"][os.path.basename(p)] = []
    allz = sorted({d for v in c["per_pdf"].values() for d in v})
    if "oa" not in c:
        c["oa"] = oa_lookup(allz)
    found = {d: c["oa"][d] for d in allz if d in c["oa"]}
    missing = [d for d in allz if d not in c["oa"]]
    if "crossref" not in c:
        cr = {}
        for d in missing:
            r = get("https://api.crossref.org/works/" + urllib.parse.quote(d))
            if r:
                parts = (r["message"].get("issued") or {}).get("date-parts") or [[None]]
                cr[d] = parts[0][0]
            time.sleep(0.5)
        c["crossref"] = cr
    post = {d: v for d, v in found.items() if v[1] and v[1] >= 2018}
    if "boolean" not in c:
        c["boolean"] = sorted(oa_lookup(list(post), extra=f",title_and_abstract.search:{QUERY}"))
    json.dump(c, open(CACHE, "w"), indent=0)

    corpus = {r["id"].rsplit("/", 1)[-1] for r in csv.DictReader(open("papers/corpus_all.csv", encoding="utf-8")) if r.get("id")}
    cr_post = sorted(d for d, y in c["crossref"].items() if y and y >= 2018)
    print("# Known-item test of OpenAlex coverage\n")
    print("Known items: DOIs read from the reference lists of the full texts (papers/pdf) published from 2020 onward.\n")
    for label, keep in (("All full texts", lambda f: True), ("Reviews and surveys only", lambda f: is_rev.get(f, False))):
        z = sorted({d for f, v in c["per_pdf"].items() if keep(f) for d in v})
        fz = [d for d in z if d in found]
        pz = [d for d in fz if d in post]
        cz = [d for d in z if d in cr_post]
        nb = len([d for d in pz if d in set(c["boolean"])])
        nc = len([d for d in pz if found[d][0] in corpus])
        print(f"## {label}\n")
        print(f"- Full texts: {len([f for f in c['per_pdf'] if keep(f)])}; distinct DOIs: {len(z)}; found in OpenAlex: {len(fz)}; "
              f"not found: {len(z) - len(fz)}, of which Crossref confirms {len([d for d in z if d in c['crossref']])} as existing.")
        cov = len(pz) / (len(pz) + len(cz)) if pz or cz else float("nan")
        print(f"- Published 2018 or later: {len(pz)} in OpenAlex; {len(cz)} confirmed by Crossref but absent from OpenAlex; "
              f"coverage {len(pz)} / {len(pz) + len(cz)} = {100 * cov:.1f}%.")
        print(f"- Of the {len(pz)} post-2018 items in OpenAlex, {nb} ({100 * nb / max(len(pz), 1):.0f}%) match the stream-3/4 boolean query and "
              f"{nc} ({100 * nc / max(len(pz), 1):.0f}%) are in the review corpus (not recall estimates: reference lists include many "
              "items outside this review's scope).\n")
    print("## Post-2018 DOIs confirmed by Crossref but absent from OpenAlex\n")
    for d in cr_post:
        print(f"- {d} ({c['crossref'][d]})")


if __name__ == "__main__":
    main()
