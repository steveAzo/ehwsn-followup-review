"""Audit excerpt kit for RQ3 coding (fields A1-A10). Source text only, grouped by the field it may inform;
never a suggested code. Rerun after new full texts arrive; papers without text are listed as pending.
Usage (from Paper6): python -I src/lit/make_audit_kit.py
Output: papers/audit/audit_excerpts.md
"""
import glob
import os
import re
import sys

import pandas as pd

CUES = {
    "A1/A2 harvest model and source": r"\b(trace|dataset|data set|NREL|NSRDB|measured|real[- ]world|Bernoulli|Markov|Poisson|i\.i\.d|uniform(ly)? distributed|constant (harvest|energy|power)|solar|indoor|thermal|vibration|RF energy|wind)\b",
    "A3 evaluation length": r"\b(\d+\s*(days?|weeks?|months?|years?|hours?)|simulation time|duration)\b",
    "A4 storage model": r"\b(battery|capacitor|supercap\w*|storage|leak\w*|charging efficiency|capacity)\b",
    "A5 baselines": r"\b(compar\w+ (with|to|against)|baseline|benchmark|outperform\w*|state[- ]of[- ]the[- ]art)\b",
    "A6 metrics": r"\b(metric|defined as|throughput|lifetime|delay|latency|packet delivery|PDR|error|accuracy|duty[- ]cycle)\b",
    "A7 tuning": r"\b(tun(ed|ing)|parameter(s)? (were|was|are) (set|chosen|selected)|optimal value|grid search|cross[- ]validation|training (set|data))\b",
    "A8 code and data": r"(github|gitlab|zenodo|figshare|code is available|available (at|online|upon request)|open[- ]source)",
    "A10 sites or traces": r"\b(location|site|station|city|deployment)s?\b",
}
MAXHITS = 6


def sentences(text):
    flat = re.sub(r"\s+", " ", text)
    return re.split(r"(?<=[.!?])\s+(?=[A-Z])", flat)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    s = pd.read_csv("papers/audit/audit_sheet.csv", dtype=str, keep_default_na=False)
    texts = {os.path.basename(p)[:-4].rsplit("_", 1)[-1]: p for p in glob.glob("papers/txt/*.txt")}
    pending = []
    with open("papers/audit/audit_excerpts.md", "w", encoding="utf-8") as fh:
        fh.write("# Audit excerpts (fields A1-A10)\n\nSource sentences grouped by the field they may inform. Read the full paper where these are not enough. "
                 "Code in papers/audit/audit_sheet.csv using docs/PART1_PROTOCOL.md, Section 4.\n\n")
        for _, r in s.iterrows():
            if r["id"] not in texts:
                pending.append(r["n"])
                continue
            sents = sentences(open(texts[r["id"]], encoding="utf-8", errors="replace").read())
            body = sents[len(sents) // 5:]  # skip abstract and most of the introduction
            fh.write(f"## n {r['n']}. {r['title']}\n\n{r['year']}; {r['F1 section']}; id {r['id']}; full text: {os.path.relpath(texts[r['id']]).replace(os.sep, '/')}\n\n")
            for field, rx in CUES.items():
                hits = [x.strip() for x in body if re.search(rx, x, re.I) and 40 < len(x) < 600][:MAXHITS]
                if hits:
                    fh.write(f"{field}:\n" + "".join(f"- {h}\n" for h in hits) + "\n")
        fh.write(f"\n## Pending (no full text yet): n {', '.join(pending)}\n")
    print("excerpts for", len(s) - len(pending), "papers; pending", len(pending))


if __name__ == "__main__":
    main()
