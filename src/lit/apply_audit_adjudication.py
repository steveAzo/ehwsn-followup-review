"""Apply the audit adjudication (docs/ADJUDICATION_AUDIT.md) and write papers/audit/audit_final.csv.

audit_final.csv = coder 1's sheet (all 100 papers) with the adjudicated value on every field where the two coders
disagreed in the blind 20-paper subset. Coder 1's and coder 2's sheets are not changed. Reliability statistics are
those computed before adjudication (results/audit_agreement.txt).
Usage (from Paper6): python -I src/lit/apply_audit_adjudication.py
"""
import sys

import pandas as pd

# (n, field, adjudicated value, side followed, reason)
DECISIONS = [
    ("18", "A7 tuned on reported data", "yes", "coder 2", "Both coders' notes say the policies were fitted to and tested on the same NSRDB data (no split)."),
    ("89", "A6 metrics defined (y/n per metric)", "MRE (y); RMSE (y); survival time (y); task completion rate (y)", "coder 2",
     "The paper defines both: 'Survival time is the total time when the node is active. Task completion rate is the number of tasks completed in a unit time.'"),
    ("149", "A5 baselines", "independent", "coder 2", "Compared with static and adaptive GPS sampling (generic methods by others) and an offline optimum."),
    ("149", "A6 metrics defined (y/n per metric)", "tracking error (y); MAPE (y)", "coder 2",
     "MAPE is given with a formula; energy consumption is reported as a measured quantity, not used as a comparison metric."),
    ("173", "A2 harvest source(s)", "outdoor_solar; indoor_light", "coder 2", "The thesis includes an indoor 'extreme test' besides the sundeck field tests."),
    ("173", "A10 sites or traces", "2", "coder 2", "Sundeck site plus the indoor test site."),
    ("173", "A6 metrics defined (y/n per metric)", "time dead Td% (y); service duty cycle Ds% (y)", "coder 2", "The thesis defines its metrics as Td% and Ds%."),
    ("248", "A1 harvest model", "iid_random", "coder 2", "Eq. 7: HR = rand(EHmin, EHmax), drawn uniformly each round."),
    ("302", "A7 tuned on reported data", "yes", "coder 1", "'Results obtained after training and running ACES on the same 15 days of data lighting traces.'"),
    ("307", "A7 tuned on reported data", "no", "coder 1", "alpha = 0.7 is taken from another paper [37]; guide: parameters taken from elsewhere are 'no'."),
    ("391", "A4 storage model", "finite_capacity; efficiency", "coder 1", "System model states 2,500 mAh capacity and efficiency 0.66 (NiMH) or 80-90% (Li-ion)."),
    ("511", "A2 harvest source(s)", "outdoor_solar", "coder 1", "Wind turbines are named in the system description, but the evaluated case study is solar only."),
    ("511", "A5 baselines", "own_only", "coder 2", "The baseline [19] has the same first author; guide: authors' own earlier methods are 'own_only'."),
    ("511", "A9 implementable as written", "yes_with_assumptions", "coder 1",
     "The missing harvest amounts prevent reproducing the evaluation, not implementing the method (A9 concerns the method)."),
    ("516", "A5 baselines", "own_only", "coder 2", "The baseline DCoSG [7] shares authors with this paper."),
    ("531", "A1 harvest model", "none", "coder 1", "Coder 2 coded from the abstract only (full text arrived later); the full text shows harvesting is not modelled."),
    ("531", "A4 storage model", "not_modelled", "coder 1", "Full text: no store is modelled (coder 2 had the abstract only)."),
    ("531", "A5 baselines", "none", "coder 1", "Full text: no comparison with other methods (coder 2 had the abstract only)."),
    ("531", "A8 code / data available", "code no; data not_applicable", "coder 2", "Sensor readings are generated in the Cooja simulator, i.e. synthetic; guide: synthetic only is 'not_applicable'."),
    ("531", "A9 implementable as written", "no", "coder 1", "Full text: the weightage calculation and the ranking rule are not defined (coder 2 had the abstract only)."),
    ("627", "A10 sites or traces", "1", "coder 2", "Two time windows from one station (NREL MIDC, Oahu) are one site."),
    ("652", "A1 harvest model", "none", "coder 2", "Only node-to-node SWIPT transfer (zero-sum, Eqs. 8-9); no ambient harvest model in the evaluation."),
    ("652", "A4 storage model", "ideal_unbounded", "coder 2", "Only an initial energy is given; no capacity limit."),
    ("652", "A8 code / data available", "code no; data not_applicable", "coder 2", "Synthetic simulation only; guide: 'not_applicable'."),
    ("895", "A9 implementable as written", "yes", "coder 2", "Coder 1's note lists no assumption; the guide requires listing one for 'yes_with_assumptions'."),
    ("920", "A7 tuned on reported data", "no", "coder 1", "Both coders' notes report a disjoint train/evaluation split."),
]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = pd.read_csv("papers/audit/audit_sheet.csv", dtype=str, keep_default_na=False)
    b = pd.read_csv("papers/audit/coder2_audit.csv", dtype=str, keep_default_na=False)
    f = a.copy()
    f["adjudicated_fields"] = ""
    for n, field, val, side, why in DECISIONS:
        i = f.index[f.n == n][0]
        c1 = a.at[i, field]
        c2 = b[b.n == n][field].iloc[0]
        assert val in (c1, c2) or side, (n, field)
        f.at[i, field] = val
        f.at[i, "adjudicated_fields"] = (f.at[i, "adjudicated_fields"] + "; " if f.at[i, "adjudicated_fields"] else "") + field.split(" ")[0]
    f.to_csv("papers/audit/audit_final.csv", index=False)
    L = ["# Audit adjudication (2026-11-25)", "",
         "Reliability on the blind 20-paper subset was computed before adjudication: results/audit_agreement.txt. Adjudication was delegated by the authors to the assistant, "
         "applying papers/audit/CODING_GUIDE.md to each paper's text; each decision and its reason are listed below. Applied by src/lit/apply_audit_adjudication.py; "
         "the result is papers/audit/audit_final.csv (coder 1's 100 papers with adjudicated values). Both coders' sheets are unchanged.", "",
         f"Field disagreements: {len(DECISIONS)} across {len({d[0] for d in DECISIONS})} papers. Followed coder 1: {sum(d[3] == 'coder 1' for d in DECISIONS)}; coder 2: {sum(d[3] == 'coder 2' for d in DECISIONS)}.", "",
         "| n | Field | Coder 1 | Coder 2 | Adjudicated | Reason |", "|---|---|---|---|---|---|"]
    for n, field, val, side, why in DECISIONS:
        c1 = a[a.n == n][field].iloc[0]
        c2 = b[b.n == n][field].iloc[0]
        L.append(f"| {n} | {field.split(' ')[0]} | {c1} | {c2} | {val} | {why} |")
    L += ["", "Not coded (2 of 100): n 114 (full text not yet obtained) and n 726 (the downloaded file is a different document; OR-AHaD appears only in its reference list). Both need the correct PDF."]
    open("docs/ADJUDICATION_AUDIT.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(L[4])


if __name__ == "__main__":
    main()
