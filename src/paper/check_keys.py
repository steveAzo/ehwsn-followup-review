"""Check that every \\cite key in the hand-written sections resolves to a work listed in draft/cite_ids.txt
(keys in refs_oa.bib are regenerated from OpenAlex, so author-year suffixes could shift when entries are added).
Prints the citations that resolve to a work outside the list, and author-year groups with several listed works.
Usage (from Paper6): python -I src/paper/check_keys.py
"""
import csv
import re
import sys
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")
rows = list(csv.DictReader(open("draft/oa_keys.csv", encoding="utf-8")))
k2id = {r["key"]: r for r in rows}
intended = {l.split("#")[0].strip().lower() for l in open("draft/cite_ids.txt", encoding="utf-8") if l.split("#")[0].strip()}
bad = []
for f in ["sec_synthesis", "sec_related", "sec_review_method", "sec_eval_method", "sec_eval_results", "sec_intro",
          "sec_discussion", "sec_appendix", "sec_review_results"]:
    s = open(f"draft/{f}.tex", encoding="utf-8").read()
    for g in re.findall(r"\\cite\{([^}]+)\}", s):
        for key in g.split(","):
            r = k2id.get(key.strip())
            if r and r["id"].lower() not in intended and r["doi"].lower() not in intended:
                bad.append((f, key.strip(), r["title"][:80]))
print("citations resolving outside the intended list:", len(bad))
for b in bad:
    print("  ", b)
base = Counter(re.sub(r"[a-z]$", "", r["key"]) for r in rows if r["id"].lower() in intended)
print("author-year groups with several intended works:", [b for b, c in base.items() if c > 1])
sys.exit(1 if bad else 0)
