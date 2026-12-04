"""Identification stream 3 (protocol change 5, 2026-11-25): year-stratified, citation-ranked
boolean search in OpenAlex. For each publication year 2018-2026, the 200 most-cited works
matching the boolean query are retrieved with abstracts.

Usage: python -I src/lit/oa_boolean_stream.py papers/search/boolean_stream.jsonl
"""
import json, sys, time, urllib.parse, urllib.request

UA = {"User-Agent": "Paper6-litreview/0.1"}
QUERY = ('("energy harvesting" OR "energy-harvesting" OR "battery-free" OR "batteryless" OR "self-powered" '
         'OR "wireless power transfer") AND ("sensor network" OR "sensor node" OR "internet of things" OR "IoT")')
PER_YEAR = 200


def abstract(w):
    inv = w.get("abstract_inverted_index") or {}
    pos = [(i, word) for word, idx in inv.items() for i in idx]
    return " ".join(word for _, word in sorted(pos))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    out = sys.argv[1]
    with open(out, "w", encoding="utf-8") as fh:
        for year in range(2018, 2027):
            filt = f"title_and_abstract.search:{QUERY},publication_year:{year}"
            url = "https://api.openalex.org/works?" + urllib.parse.urlencode(
                {"filter": filt, "sort": "cited_by_count:desc", "per-page": PER_YEAR,
                 "mailto": "research-scoping@users.noreply.org"})
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120))
            print(year, "total", r["meta"]["count"], "retrieved", len(r["results"]))
            for w in r["results"]:
                fh.write(json.dumps({
                    "q": f"boolean stream {year}", "id": w["id"], "title": w["display_name"],
                    "year": w["publication_year"], "type": w.get("type"),
                    "venue": ((w.get("primary_location") or {}).get("source") or {}).get("display_name"),
                    "cites": w["cited_by_count"], "doi": w.get("doi"),
                    "pdf": (w.get("best_oa_location") or {}).get("pdf_url"),
                    "authors": [a["author"]["display_name"] for a in w.get("authorships", [])][:6],
                    "abstract": abstract(w)}) + "\n")
            time.sleep(2)


if __name__ == "__main__":
    main()
