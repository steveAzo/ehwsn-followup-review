"""RQ1 map and RQ2 agenda evidence from papers/screen/screening_final_all.csv (included papers).
RQ1: papers by section (F1) and year band; contribution type (F3) by section.
RQ2: papers addressing each 2018 agenda item (F2), by year band, with the three most-cited exemplars (OpenAlex citations).
Usage (from Paper6): python -I src/lit/map_tables.py > results/map_agenda.md
"""
import re
import sys

import pandas as pd

AGENDA = {"C1": "Universal (multi-source) harvester and adaptive power conditioning",
          "C2": "Stochastic modelling of harvested energy; learning under uncertainty",
          "C3": "Network energy optimisation with heterogeneous harvesting rates",
          "F1": "Network-wide protocol design: network-neutral operation (NNO)",
          "F2": "Prediction models beyond solar; network-wide prediction",
          "F3": "Energy-harvesting wearables (kinetic-energy activity recognition)",
          "F4": "Capacity of energy-harvesting channels (finite battery)",
          "F5": "Joint transmitter-receiver analysis (energy-harvesting receivers)",
          "F6": "New communication technologies (VLC, underwater, underground, NB-IoT)"}
SECTION = {"S3": "Sources and harvesters", "S4.1": "Storage", "S4.2": "Energy prediction", "S4.3": "Power management",
           "S5.1": "PHY", "S5.2": "MAC", "S5.3": "Routing and clustering", "S5.4": "Cross-layer", "S5.5": "Simulation, emulation, traces",
           "S6": "Performance modelling", "S7": "Applications", "N-batteryfree": "New: battery-free and intermittent",
           "N-learning": "New: learning-based control", "N-WPT/UAV": "New: wireless charging, WRSN, UAV",
           "N-LPWAN": "New: LPWAN", "N-other": "New: other"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    f = pd.read_csv("papers/screen/screening_final_all.csv", dtype=str, keep_default_na=False)
    c = pd.read_csv("papers/corpus_all.csv", dtype=str, keep_default_na=False)[["id", "cites", "venue"]]
    inc = f[f["decision (include/exclude)"].str.lower() == "include"].merge(c, on="id", how="left")
    inc["cites"] = pd.to_numeric(inc.cites, errors="coerce").fillna(0).astype(int)
    inc["band"] = pd.cut(inc.year.astype(int), [2017, 2020, 2023, 2026], labels=["2018-2020", "2021-2023", "2024-2026"])
    print(f"# RQ1 map and RQ2 agenda evidence (included papers: {len(inc)})\n")
    print("## RQ1. Papers by section and year band\n\n| Section | 2018-2020 | 2021-2023 | 2024-2026 | Total | Share |\n|---|---|---|---|---|---|")
    t = pd.crosstab(inc["F1 section"], inc.band)
    for s in SECTION:
        if s in t.index:
            r = t.loc[s]
            print(f"| {SECTION[s]} | {r.iloc[0]} | {r.iloc[1]} | {r.iloc[2]} | {r.sum()} | {100 * r.sum() / len(inc):.1f}% |")
    print("\n## RQ1. Contribution type by section\n")
    ct = pd.crosstab(inc["F1 section"].map(SECTION), inc["F3 contribution type"])
    print(ct.to_markdown() if hasattr(ct, "to_markdown") else ct.to_string())
    print("\n## RQ2. 2018 agenda items: papers addressing each\n\n| Item | Agenda item (2018 review, Section 8) | Papers | 2018-2020 | 2021-2023 | 2024-2026 | Most-cited exemplars |\n|---|---|---|---|---|---|---|")
    items = inc["F2 agenda items"].map(lambda v: {t.strip() for t in re.split(r"[;,]", v) if t.strip() and t.strip() != "none"})
    for k, desc in AGENDA.items():
        m = items.map(lambda s, k=k: k in s)
        sub = inc[m].sort_values("cites", ascending=False)
        by = [int((sub.band == b).sum()) for b in ["2018-2020", "2021-2023", "2024-2026"]]
        ex = "; ".join(f"n {r.n} ({r.year}, {r.cites} cites)" for _, r in sub.head(3).iterrows()) or "-"
        print(f"| {k} | {desc} | {len(sub)} | {by[0]} | {by[1]} | {by[2]} | {ex} |")
    print(f"\nPapers addressing no agenda item: {int((items.map(len) == 0).sum())} of {len(inc)}.")


if __name__ == "__main__":
    main()
