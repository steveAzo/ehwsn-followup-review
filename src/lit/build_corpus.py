"""Merge OpenAlex hits into one screened corpus and tag each record to the 2018 review's sections.

Inputs: papers/search/*.jsonl. Output: papers/corpus.csv (one row per work, deduplicated by OpenAlex id and title).
Screen (first pass, title+abstract keywords): must mention harvesting or a battery-free/self-powered/wireless-power
concept AND a sensor/IoT/network context. Records from the citing set that fail the screen are kept with relevant=0.
Usage (from Paper6/papers): python -I ../src/lit/build_corpus.py
"""
import csv
import glob
import json
import re
import sys

EH = r"harvest|intermittent power|indoor photovolta|harvested energy|energy scaveng|battery[- ]?less|battery[- ]free|self[- ]powered|energy[- ]neutral|" \
     r"wireless power transfer|wireless[- ]powered|swipt|rechargeable sensor|wireless charging|backscatter|intermittent comput|" \
     r"solar[- ]powered|nanogenerator|microbial fuel cell|thermoelectric|piezoelectric|rf energy|ambient energy|energy autonomous|perpetual"
CTX = r"sensor|iot|internet of things|network|node|device|wireless"

TAGS = [  # (section of the 2018 review or new theme, regex on title+abstract)
    ("S3 sources/harvesters", r"photovolta|solar cell|thermoelectric|piezoelectric|triboelectric|nanogenerator|rectenna|rf energy harvest|vibration|\bwind\b|hydro|microbial fuel|hybrid energy harvest|kinetic"),
    ("S4.1 storage", r"supercapacitor|super-capacitor|battery degradation|storage sizing|energy storage|lithium|capacitor"),
    ("S4.2 energy prediction", r"predict|forecast|ewma|wcma|pro-energy|lstm"),
    ("S4.3 power management", r"power management|energy management|energy[- ]neutral|duty[- ]cycl|task scheduling|scheduling|energy allocation|budget"),
    ("S5.1 PHY", r"transmission power|power control|mimo|beamform|coding|modulation|backscatter|swipt|information and power"),
    ("S5.2 MAC", r"\bmac\b|medium access|wake[- ]up radio|polling|csma|tdma|receiver[- ]initiated"),
    ("S5.3 routing/clustering", r"routing|cluster|multi-hop|multihop|opportunistic"),
    ("S5.4 cross-layer", r"cross[- ]layer"),
    ("S5.5 simulation/emulation/traces", r"simulat|emulat|testbed|dataset|traces|benchmark|ns-3|omnet|cooja"),
    ("S6 performance modelling", r"markov|queue|age of information|outage|throughput analysis|stochastic geometry|lifetime analysis|analytical model"),
    ("S7 applications", r"water quality|air quality|animal|wildlife|livestock|structural health|bridge|disaster|flood|wildfire|landslide|agricultur|health monitoring|wearable|pipeline|smart city"),
    ("NEW batteryless/intermittent", r"battery[- ]?less|battery[- ]free|intermittent|checkpoint"),
    ("NEW learning-based control", r"reinforcement learning|deep learning|machine learning|q-learning|neural network|tinyml"),
    ("NEW wireless charging/WRSN/UAV", r"mobile charger|wireless rechargeable|charging vehicle|\buav\b|drone|wireless power transfer|wireless[- ]powered"),
    ("NEW LPWAN", r"\blora|lpwan|nb-iot|sigfox|\bble\b|bluetooth|zigbee|802\.15\.4"),
]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows, titles = {}, {}
    for f in sorted(glob.glob("search/*.jsonl")):
        src = f.split("\\")[-1].split("/")[-1].replace(".jsonl", "")
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            t = re.sub(r"[^a-z0-9]", "", (r.get("title") or "").lower())
            key = titles.get(t, r["id"])
            if key in rows:
                rows[key]["sources"].add(src)
                if r.get("q"):
                    rows[key]["queries"].add(r["q"])
                continue
            titles[t] = r["id"]
            r["sources"], r["queries"] = {src}, ({r["q"]} if r.get("q") else set())
            rows[r["id"]] = r
    out = []
    for r in rows.values():
        text = f"{r.get('title') or ''} {r.get('abstract') or ''}".lower()
        ctx_ok = bool(re.search(CTX, text)) or not r.get("abstract")  # title-only records: harvesting term suffices
        rel = int(bool(re.search(EH, text)) and ctx_ok and (r.get("year") or 0) >= 2018)
        tags = [name for name, rx in TAGS if re.search(rx, text)]
        survey = int(bool(re.search(r"survey|review|overview|tutorial|state[- ]of[- ]the[- ]art|taxonom|systematic", (r.get("title") or ""), re.I)))
        out.append({"id": r["id"].rsplit("/", 1)[-1], "year": r.get("year"), "cites": r.get("cites"), "relevant": rel, "survey": survey,
                    "cites_anchor": int("citing_anchor" in r["sources"]), "title": r.get("title"), "venue": r.get("venue"),
                    "doi": (r.get("doi") or "").replace("https://doi.org/", ""), "oa_pdf": r.get("pdf") or "",
                    "authors": "; ".join(r.get("authors") or []), "tags": " | ".join(tags),
                    "has_abstract": int(bool(r.get("abstract"))), "queries": " || ".join(sorted(r["queries"]))})
    out.sort(key=lambda x: (-x["relevant"], -(x["cites"] or 0)))
    with open("corpus.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    rel = [o for o in out if o["relevant"]]
    print("records", len(out), "relevant", len(rel), "surveys(relevant)", sum(o["survey"] for o in rel),
          "cite anchor & relevant", sum(o["cites_anchor"] for o in rel), "with OA pdf", sum(1 for o in rel if o["oa_pdf"]))
    from collections import Counter
    c = Counter(t for o in rel for t in o["tags"].split(" | ") if t)
    for k, v in sorted(c.items()):
        print(f"  {k:35s} {v}")
    print("untagged", sum(1 for o in rel if not o["tags"]))


if __name__ == "__main__":
    main()
