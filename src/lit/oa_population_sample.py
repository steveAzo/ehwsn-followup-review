"""Identification stream 4 (protocol change 5): seeded simple random sample of 150 records from the
full boolean population (2018-2026), used to estimate the in-scope size of the field and to check
whether the map's distribution is representative.
Usage: python -I src/lit/oa_population_sample.py papers/search/population_sample.jsonl
"""
import json, sys, urllib.parse, urllib.request
sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from oa_boolean_stream import QUERY, UA, abstract

SEED, N = 2026112501, 150


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    filt = f"title_and_abstract.search:{QUERY},from_publication_date:2018-01-01,to_publication_date:2026-12-31"
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(
        {"filter": filt, "sample": N, "seed": SEED, "per-page": N, "mailto": "research-scoping@users.noreply.org"})
    r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120))
    print("population", r["meta"]["count"], "sampled", len(r["results"]))
    with open(sys.argv[1], "w", encoding="utf-8") as fh:
        for w in r["results"]:
            fh.write(json.dumps({
                "q": "population sample", "id": w["id"], "title": w["display_name"], "year": w["publication_year"],
                "type": w.get("type"), "venue": ((w.get("primary_location") or {}).get("source") or {}).get("display_name"),
                "cites": w["cited_by_count"], "doi": w.get("doi"), "pdf": (w.get("best_oa_location") or {}).get("pdf_url"),
                "authors": [a["author"]["display_name"] for a in w.get("authorships", [])][:6],
                "abstract": abstract(w)}) + "\n")


if __name__ == "__main__":
    main()
