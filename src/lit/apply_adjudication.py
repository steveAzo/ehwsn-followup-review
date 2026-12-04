"""Apply the screening adjudication (docs/ADJUDICATION_SCREENING.md; protocol change 3).

1. Enters coder 1's seven missing exclusion codes in papers/screen/screening_sheet.csv, transcribed from coder 1's
   own notes (X-ANCHOR, X-I1, X-I3; protocol change 1). No other cell of coder 1's sheet is changed.
2. Writes papers/screen/screening_final.csv: coder 1's sheet with the adjudicated decisions, plus columns
   'adjudication' (what changed) and 'adjudication_reason'. Codes for newly included records follow coder 1's
   coding of the closest comparable record (named in the reason).
3. Applies the audit replacement rule (protocol change 2) to any sampled paper now excluded.
Usage (from Paper6): python -I src/lit/apply_adjudication.py
"""
import sys

import pandas as pd

D, X = "decision (include/exclude)", "exclusion code (E1-E5)"
F1, F2, F2Q, F3 = "F1 section", "F2 agenda items", "F2 quote", "F3 contribution type"

MISSING_CODES = {"48": "X-ANCHOR", "60": "X-I1", "291": "X-I1", "638": "X-I1", "878": "X-I1", "484": "X-I3", "522": "X-I3"}

E1_READING = ("E1 reading applied: a harvester, rectenna, or transducer paper is included only if it powers or is evaluated "
              "with a sensor node or sensing system; a resistive test load or a stated motivation ('to power sensors') is not enough.")

DECISIONS = {  # n: (decision, code, F1, F2, F2 quote, F3, reason)
    "55": ("exclude", "E3", "", "", "", "",
           "Sample disagreement. 'Harvest' occurs once in the full text, in the title; the protocol is generic underwater routing (E3)."),
    "230": ("include", "", "N-learning", "C2; F1",
            "\"The goal of the whole network is to maintain an energy neutrality state and to maximize the effective data throughput in the network\"",
            "method",
            "Sample disagreement. Not a superseded version: the same authors' journal paper (n 407) uses cooperative Q-learning and SARSA(lambda), "
            "this paper Q-learning and PPO, so its method appears nowhere else. Codes follow coder 1's coding of n 407."),
    "532": ("include", "", "S7", "none", "", "system",
            "Sample disagreement. The node is designed for harvested supply; 'harvest' occurs 40 times and three harvesting scenarios are analysed (I1, I2). "
            "Codes follow coder 1's coding of comparable self-powered monitoring systems (e.g. n 34, 46)."),
    "574": ("exclude", "E1", "", "", "", "",
            "Sample, code disagreement only (both excluded). A review of wave-harvester mechanisms with no sensor node: device physics (E1), not a grid energy-system study (E2)."),
    "597": ("exclude", "E1", "", "", "", "", "Sample disagreement. Stand-alone rectenna case study, no node. " + E1_READING),
    "696": ("exclude", "E1", "", "", "", "", "Sample disagreement. Stand-alone rectenna design with a resistive load, no node. " + E1_READING),
    "913": ("include", "", "S7", "none", "", "system",
            "Sample disagreement. The network's nodes run on on-node harvested energy (I1); the PV plant is the application, and E2 targets grid-scale energy "
            "systems themselves. Codes follow coder 1's coding of comparable self-powered monitoring systems."),
    "77": ("exclude", "E1", "", "", "", "", "Outside sample, flagged by the E1 rule. Review of rectenna components; no node. " + E1_READING),
    "260": ("exclude", "E1", "", "", "", "", "Outside sample, flagged by the E1 rule. Rectenna with resistive load, 'feasible to power wireless sensors'. " + E1_READING),
    "409": ("exclude", "E1", "", "", "", "", "Outside sample, flagged by the E1 rule. Metasurface and rectenna design; nodes named as motivation only. " + E1_READING),
    "418": ("exclude", "E1", "", "", "", "", "Outside sample, flagged by the E1 rule. Review of piezoelectric materials and transducers for wearables; no node. " + E1_READING),
    "526": ("exclude", "E1", "", "", "", "", "Outside sample, flagged by the E1 rule. Wrist transducer output (0.3-0.5 mV) only; no node. " + E1_READING),
}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = pd.read_csv("papers/screen/screening_sheet.csv", dtype=str, keep_default_na=False)
    for n, code in MISSING_CODES.items():
        i = a.index[a.n == n][0]
        assert a.at[i, D].strip().lower() == "exclude" and a.at[i, X].strip() == "", n
        a.at[i, X] = code
    a.to_csv("papers/screen/screening_sheet.csv", index=False)
    f = a.copy()
    f["adjudication"], f["adjudication_reason"] = "", ""
    for n, (dec, code, f1, f2, f2q, f3, why) in DECISIONS.items():
        i = f.index[f.n == n][0]
        before = f.at[i, D].strip().lower() + (" " + f.at[i, X] if f.at[i, X] else "")
        f.at[i, D], f.at[i, X], f.at[i, F1], f.at[i, F2], f.at[i, F2Q], f.at[i, F3] = dec, code, f1, f2, f2q, f3
        f.at[i, "adjudication"] = f"{before} -> {dec}{' ' + code if code else ''}"
        f.at[i, "adjudication_reason"] = why
    f.to_csv("papers/screen/screening_final.csv", index=False)
    inc = (f[D].str.strip().str.lower() == "include").sum()
    print(f"final: {inc} included, {len(f) - inc} excluded; changed records: {len(DECISIONS)}")
    print(f[f[D].str.strip().str.lower() == "exclude"][X].value_counts().to_dict())

    # audit replacement rule
    order = pd.read_csv("papers/audit/audit_order.csv", dtype=str, keep_default_na=False)
    excl = set(f[f[D].str.strip().str.lower() == "exclude"].n)
    sheet = pd.read_csv("papers/audit/audit_sheet.csv", dtype=str, keep_default_na=False)
    for n in [n for n in sheet.n if n in excl]:
        st = order[order.n == n].stratum.iloc[0]
        cand = order[(order.stratum == st) & (order.sampled == "False") & (~order.n.isin(excl))].copy()
        cand["rank"] = cand["rank"].astype(int)
        new = cand.sort_values("rank").iloc[0]
        order.loc[order.n == n, "sampled"] = "replaced"
        order.loc[order.n == new.n, "sampled"] = "True"
        row = f[f.n == new.n].iloc[0]
        sheet.loc[sheet.n == n, ["n", "id", "year", "F1 section", "title"]] = [new.n, row.id, row.year, row[F1], row.title]
        print(f"audit: replaced n {n} by n {new.n} (stratum {st}, rank {new['rank']})")
        c2 = pd.read_csv("papers/audit/coder2_audit.csv", dtype=str, keep_default_na=False)
        if n in set(c2.n):
            c2.loc[c2.n == n, ["n", "id", "year", "F1 section", "title"]] = [new.n, row.id, row.year, row[F1], row.title]
            c2.to_csv("papers/audit/coder2_audit.csv", index=False)
            print("  (also in coder 2's audit sample; replaced there too)")
    sheet = sheet.sort_values("n", key=lambda s: s.astype(int))
    sheet.to_csv("papers/audit/audit_sheet.csv", index=False)
    order.to_csv("papers/audit/audit_order.csv", index=False)


if __name__ == "__main__":
    main()
