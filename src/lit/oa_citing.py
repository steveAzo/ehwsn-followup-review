"""Collect every OpenAlex work that cites a given work (cursor paging).

Usage: python -I src/lit/oa_citing.py <openalex_id> <out.jsonl>
"""
import json
import sys
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "Paper6-litreview/0.1"}

MAIL = "research-scoping@users.noreply.org"


def abstract(w):
    inv = w.get("abstract_inverted_index") or {}
    pos = [(i, word) for word, idx in inv.items() for i in idx]
    return " ".join(word for _, word in sorted(pos))


def main():
    wid, out = sys.argv[1], sys.argv[2]
    page, n = 1, 0
    with open(out, "w", encoding="utf-8") as fh:
        while True:
            params = {"filter": f"cites:{wid}", "per-page": 200, "page": page}
            r = json.load(urllib.request.urlopen(urllib.request.Request("https://api.openalex.org/works?" + urllib.parse.urlencode(params), headers=UA), timeout=90))
            for w in r["results"]:
                loc = w.get("primary_location") or {}
                fh.write(json.dumps({
                    "id": w["id"], "title": w["display_name"], "year": w["publication_year"],
                    "venue": (loc.get("source") or {}).get("display_name"), "type": w.get("type"),
                    "cites": w["cited_by_count"], "doi": w.get("doi"),
                    "pdf": (w.get("best_oa_location") or {}).get("pdf_url"),
                    "is_oa": (w.get("open_access") or {}).get("is_oa"),
                    "authors": [a["author"]["display_name"] for a in w.get("authorships", [])][:8],
                    "concepts": [c["display_name"] for c in (w.get("concepts") or [])[:8]],
                    "abstract": abstract(w)}) + "\n")
                n += 1
            if not r["results"] or n >= r["meta"]["count"]:
                break
            page += 1
            time.sleep(1)
    print("wrote", n)


if __name__ == "__main__":
    main()
