"""papers/corpus_all.csv: papers/corpus.csv plus the records of streams 3 and 4 (protocol change 5), same columns.
Usage (from Paper6): python -I src/lit/build_corpus_all.py
"""
import json

import pandas as pd

c = pd.read_csv("papers/corpus.csv", dtype=str, keep_default_na=False)
have = set(c.id)
rows = []
for f, q in (("papers/recall/boolean_stream_top200.jsonl", "stream 3"), ("papers/recall/population_sample.jsonl", "stream 4")):
    for line in open(f, encoding="utf-8"):
        r = json.loads(line)
        i = r["id"].rsplit("/", 1)[-1]
        if i in have:
            continue
        have.add(i)
        rows.append({"id": i, "year": str(r["year"]), "cites": str(r["cites"]), "relevant": "", "survey": "", "cites_anchor": "0",
                     "title": r["title"] or "", "venue": r["venue"] or "", "doi": (r["doi"] or "").replace("https://doi.org/", ""),
                     "oa_pdf": r.get("pdf") or "", "authors": "; ".join(r.get("authors") or []), "tags": "",
                     "has_abstract": str(int(bool(r.get("abstract")))), "queries": q})
out = pd.concat([c, pd.DataFrame(rows)], ignore_index=True)
out.to_csv("papers/corpus_all.csv", index=False)
print("records", len(out), "added", len(rows))
