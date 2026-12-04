"""Sensitivity of the stream-4 field-size estimate to records without an abstract (revision 1, 2026-12-04).

Stream-4 records were screened on title and abstract; OpenAlex has no abstract for some of them, which were then
screened on the title alone. If those records are in scope at the rate of the records with an abstract, the estimate
rises; this script reports both figures.
Usage (from Paper6): python -I src/lit/population_abstract_sens.py > results/population_abstract_sens.md
"""
import csv
import json
import math

N_POP = 11085


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def main():
    sc = {r["id"]: r["decision (include/exclude)"] for r in csv.DictReader(open("papers/screen/screening_final_all.csv", encoding="utf-8"))}
    pop = [json.loads(line) for line in open("papers/recall/population_sample.jsonl", encoding="utf-8")]
    rows = [(bool((p.get("abstract") or "").strip()), sc[p["id"].rsplit("/", 1)[-1]] == "include") for p in pop]
    n = len(rows)
    k = sum(inc for _, inc in rows)
    wa = [inc for ab, inc in rows if ab]
    na = [inc for ab, inc in rows if not ab]
    lo, hi = wilson(k, n)
    print("# Field-size estimate and records without an abstract\n")
    print(f"- Random sample: {n} records; in scope {k} ({100 * k / n:.1f}%, 95% Wilson {100 * lo:.1f}-{100 * hi:.1f}%); "
          f"estimate {N_POP * k / n:,.0f} ({N_POP * lo:,.0f}-{N_POP * hi:,.0f}) of {N_POP:,} matching records.")
    print(f"- With an abstract: {len(wa)} records, {sum(wa)} in scope ({100 * sum(wa) / len(wa):.1f}%). "
          f"Without an abstract: {len(na)} records, {sum(na)} in scope ({100 * sum(na) / len(na):.1f}%).")
    p_alt = (sum(wa) + len(na) * sum(wa) / len(wa)) / n
    print(f"- If records without an abstract were in scope at the rate of those with one: {100 * p_alt:.1f}%, "
          f"estimate {N_POP * p_alt:,.0f}.")


if __name__ == "__main__":
    main()
