"""Build the Stage 2 screening kit (docs/PART1_PROTOCOL.md, Section 3): a blank decision sheet and excerpt files.

Each excerpt shows source text only (title, venue, abstract, section headings, and the paragraph that
introduces the evaluation), never a suggested decision or code. Records without full text show the abstract only.
Also draws the second coder's blind 15% screening sample with a fixed seed.
Usage (from Paper6/papers): python -I ../src/lit/make_screening_kit.py
Outputs: screen/screening_sheet.csv, screen/excerpts_NN.md (50 records each), screen/coder2_sample.csv
"""
import csv
import glob
import json
import os
import random
import re

SEED = 20261123
EVAL = re.compile(r"\b(simulation (setup|results|parameters)|performance evaluation|experimental (setup|results|evaluation)|"
                  r"evaluation setup|results and discussion|we evaluate|we simulate|testbed)\b", re.I)


def abstracts():
    out = {}
    for f in glob.glob("search/*.jsonl"):
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            if r.get("abstract"):
                out.setdefault(r["id"].rsplit("/", 1)[-1], r["abstract"])
    return out


def headings(text):
    hs, L = [], text.split("\n")
    for i, line in enumerate(L[:-1]):
        s = line.strip()
        if re.fullmatch(r"(\d{1,2}(\.\d{1,2})?)\.?\s+[A-Z][^.]{3,70}", s) or re.fullmatch(r"[IVX]{1,5}\.\s+[A-Z][A-Z \-,&]{3,60}", s):
            hs.append(s)
        elif re.fullmatch(r"\d{1,2}(\.\d)?\.?", s) and L[i + 1][:1].isupper() and len(L[i + 1]) < 70:
            hs.append(s + " " + L[i + 1].strip())
    return hs[:30]


def eval_par(text):
    flat = re.sub(r"\s+", " ", text)
    start = len(flat) // 4  # skip the abstract and introduction
    m = EVAL.search(flat, start)
    if not m:
        return ""
    words = flat[m.start():].split(" ")[:150]
    return " ".join(words)


def main():
    rows = [r for r in csv.DictReader(open("corpus.csv", encoding="utf-8")) if r["relevant"] == "1"]
    texts = {os.path.basename(p)[:-4].rsplit("_", 1)[-1]: p for p in glob.glob("txt/*.txt")}
    abst = abstracts()
    rows.sort(key=lambda r: (r["year"], r["title"]))
    os.makedirs("screen", exist_ok=True)
    with open("screen/screening_sheet.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["n", "id", "year", "title", "full_text", "decision (include/exclude)", "exclusion code (E1-E5)",
                    "F1 section", "F2 agenda items", "F2 quote", "F3 contribution type", "notes"])
        for n, r in enumerate(rows, 1):
            w.writerow([n, r["id"], r["year"], r["title"], "yes" if r["id"] in texts else "no"] + [""] * 7)
    for b in range(0, len(rows), 50):
        with open(f"screen/excerpts_{b // 50 + 1:02d}.md", "w", encoding="utf-8") as fh:
            fh.write(f"# Screening excerpts, records {b + 1}-{min(b + 50, len(rows))}\n\nSource text only. Decide include or exclude with the criteria in docs/PART1_PROTOCOL.md, Section 3.\n\n")
            for n, r in enumerate(rows[b:b + 50], b + 1):
                fh.write(f"## {n}. {r['title']}\n\n{r['year']}; {r['venue'] or 'venue not given'}; id {r['id']}; doi {r['doi'] or '-'}\n\n")
                fh.write(f"Abstract: {abst.get(r['id'], '(no abstract in OpenAlex)')}\n\n")
                if r["id"] in texts:
                    t = open(texts[r["id"]], encoding="utf-8", errors="replace").read()
                    hs = headings(t)
                    if hs:
                        fh.write("Headings: " + " | ".join(hs) + "\n\n")
                    ep = eval_par(t)
                    if ep:
                        fh.write(f"Evaluation paragraph: {ep}\n\n")
                else:
                    fh.write("(no full text; screen on title and abstract and flag)\n\n")
    rng = random.Random(SEED)
    sample = sorted(rng.sample(range(1, len(rows) + 1), round(0.15 * len(rows))))
    with open("screen/coder2_sample.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["n", "id", "year", "title", "decision (include/exclude)", "exclusion code (E1-E5)"])
        for n in sample:
            r = rows[n - 1]
            w.writerow([n, r["id"], r["year"], r["title"], "", ""])
    print(f"records {len(rows)}; with full text {sum(r['id'] in texts for r in rows)}; excerpt files {(len(rows) + 49) // 50}; coder-2 sample {len(sample)}")


if __name__ == "__main__":
    main()
