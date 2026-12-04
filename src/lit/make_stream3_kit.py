"""Screening kit for identification streams 3 and 4 (protocol change 5, 2026-11-25).

Stream 3: for each year 2018-2026, the 60 most-cited records of the boolean OpenAlex query
(papers/recall/boolean_stream_top200.jsonl holds the top 200 per year; only the top 60 are used).
Stream 4: seeded random sample of 150 records of the same query (papers/recall/population_sample.jsonl).
Records already in papers/corpus.csv keep their earlier decision. New records that pass the same
automated screen (build_corpus EH and CTX rules) go to the kit; the stream-4 records go to the kit
whether or not they pass, because the sample estimates the population.
Outputs (papers/screen/): stream3_sheet.csv, excerpts_s3_NN.md, coder2_sample_s3.csv, and
papers/recall/stream34_records.csv (every stream record with its status).
Usage (from Paper6): python -I src/lit/make_stream3_kit.py
"""
import csv, importlib.util, json, random, re, sys

TOP = 60
SEED = 20261125
sys.stdout.reconfigure(encoding="utf-8")
spec = importlib.util.spec_from_file_location("bc", "src/lit/build_corpus.py")
bc = importlib.util.module_from_spec(spec); spec.loader.exec_module(bc)
norm = lambda t: re.sub(r"[^a-z0-9]", "", (t or "").lower())


def load(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def main():
    corpus = {r["id"]: r for r in csv.DictReader(open("papers/corpus.csv", encoding="utf-8"))}
    by_title = {norm(r["title"]): r["id"] for r in corpus.values()}
    screened = {r["id"]: r for r in csv.DictReader(open("papers/screen/screening_final.csv", encoding="utf-8"))}
    top = load("papers/recall/boolean_stream_top200.jsonl")
    s3 = []
    for y in range(2018, 2027):
        s3 += sorted([r for r in top if r["year"] == y], key=lambda r: -r["cites"])[:TOP]
    s4 = load("papers/recall/population_sample.jsonl")
    recs, kit = [], {}
    for stream, rows in (("S3", s3), ("S4", s4)):
        for r in rows:
            i = r["id"].rsplit("/", 1)[-1]
            cid = i if i in corpus else by_title.get(norm(r["title"]))
            text = f"{r.get('title') or ''} {r.get('abstract') or ''}".lower()
            auto = bool(re.search(bc.EH, text)) and (bool(re.search(bc.CTX, text)) or not r.get("abstract"))
            if cid and cid in screened:
                status = "screened earlier: " + screened[cid]["decision (include/exclude)"]
            elif cid:
                status = "in corpus, failed automated screen"
            elif auto or stream == "S4":
                status = "to screen"
                k = kit.setdefault(i, dict(r, oid=i, streams=set()))
                k["streams"].add(stream)
            else:
                status = "failed automated screen"
            recs.append({"stream": stream, "id": i, "year": r["year"], "cites": r["cites"], "auto_pass": int(auto),
                         "status": status, "corpus_id": cid or "", "title": r["title"]})
    with open("papers/recall/stream34_records.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
    rows = sorted(kit.values(), key=lambda r: (r["year"], r["title"] or ""))
    with open("papers/screen/stream3_sheet.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["n", "id", "year", "title", "stream", "decision (include/exclude)", "exclusion code (E1-E5)",
                    "F1 section", "F2 agenda items", "F2 quote", "F3 contribution type", "notes"])
        for n, r in enumerate(rows, 1):
            w.writerow([n, r["oid"], r["year"], r["title"], "+".join(sorted(r["streams"]))] + [""] * 7)
    for b in range(0, len(rows), 50):
        with open(f"papers/screen/excerpts_s3_{b // 50 + 1:02d}.md", "w", encoding="utf-8") as fh:
            fh.write(f"# Screening excerpts (streams 3 and 4), records {b + 1}-{min(b + 50, len(rows))}\n\n"
                     "Source text only. Decide include or exclude with the criteria in docs/PART1_PROTOCOL.md, Section 3, "
                     "and enter the decision in papers/screen/stream3_sheet.csv. For included records, also enter F1, F2, and F3 as before.\n\n")
            for n, r in enumerate(rows[b:b + 50], b + 1):
                doi = (r.get("doi") or "-").replace("https://doi.org/", "")
                fh.write(f"## {n}. {r['title']}\n\n{r['year']}; {r['venue'] or 'venue not given'}; id {r['oid']}; doi {doi}\n\n")
                fh.write(f"Abstract: {r.get('abstract') or '(no abstract in OpenAlex)'}\n\n")
    rng = random.Random(SEED)
    sample = sorted(rng.sample(range(1, len(rows) + 1), round(0.15 * len(rows))))
    with open("papers/screen/coder2_sample_s3.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["n", "id", "year", "title", "decision (include/exclude)", "exclusion code (E1-E5)"])
        for n in sample:
            r = rows[n - 1]; w.writerow([n, r["oid"], r["year"], r["title"], "", ""])
    from collections import Counter
    print(Counter((x["stream"], x["status"]) for x in recs))
    print("kit records", len(rows), "excerpt files", (len(rows) + 49) // 50, "coder-2 sample", len(sample))


if __name__ == "__main__":
    main()
