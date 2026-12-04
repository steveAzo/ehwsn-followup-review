"""Generate LaTeX table bodies for Part I from the result files (no hand transcription).
Usage (from Paper6): python -I src/paper/make_tables.py
"""
import re
import pandas as pd

SECTION = [("S3", "Sources and harvesters"), ("S4.1", "Storage"), ("S4.2", "Energy prediction"), ("S4.3", "Power management"),
           ("S5.1", "PHY"), ("S5.2", "MAC"), ("S5.3", "Routing and clustering"), ("S5.4", "Cross-layer"),
           ("S5.5", "Simulation, emulation, and traces"), ("S6", "Performance modelling"), ("S7", "Applications"),
           ("N-batteryfree", "Battery-free and intermittent (new)"), ("N-learning", "Learning-based control (new)"),
           ("N-WPT/UAV", "Wireless charging, WRSN, and UAV (new)"), ("N-LPWAN", "LPWAN (new)"), ("N-other", "Other (new)")]
RATING = {"C1": "Partly delivered", "C2": "Partly delivered", "C3": "Partly delivered, fading", "F1": "Open", "F2": "Open",
          "F3": "Partly delivered", "F4": "In communication theory only", "F5": "In communication theory only", "F6": "Partly delivered"}
SHORT = {"C1": "Universal multi-source harvester", "C2": "Stochastic modelling and learning", "C3": "Network energy optimisation",
         "F1": "Network-neutral operation", "F2": "Prediction beyond solar", "F3": "Harvesting wearables",
         "F4": "Harvesting channel capacity", "F5": "Transmitter-receiver analysis", "F6": "New communication technologies"}


def esc(s):
    return str(s).replace("%", r"\%").replace("&", r"\&").replace("_", r"\_")


def main():
    f = pd.read_csv("papers/screen/screening_final_all.csv", dtype=str, keep_default_na=False)
    inc = f[f["decision (include/exclude)"].str.lower() == "include"].copy()
    inc["band"] = pd.cut(inc.year.astype(int), [2017, 2020, 2023, 2026], labels=["a", "b", "c"])
    t = pd.crosstab(inc["F1 section"], inc.band)
    L = [r"\begin{table}[tbp]", r"\caption{Included papers by section of the 2018 review and by post-2018 theme}", r"\label{tab:map}",
         r"\begin{tabular}{lrrrrr}", r"\toprule", r"Section or theme & 2018--2020 & 2021--2023 & 2024--2026 & Total & Share (\%) \\", r"\midrule"]
    for k, name in SECTION:
        if k in t.index:
            r = t.loc[k]
            L.append(f"{esc(name)} & {r.iloc[0]} & {r.iloc[1]} & {r.iloc[2]} & {r.sum()} & {100 * r.sum() / len(inc):.1f} \\\\")
    L += [r"\midrule", f"All & {(inc.band == 'a').sum()} & {(inc.band == 'b').sum()} & {(inc.band == 'c').sum()} & {len(inc)} & 100.0 \\\\", r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    open("draft/unused/tab_map_body.tex", "w", encoding="utf-8").write("\n".join(L) + "\n")
    items = inc["F2 agenda items"].map(lambda v: {x.strip() for x in re.split(r"[;,]", v) if x.strip() and x.strip() != "none"})
    L = [r"\begin{table}[tbp]", r"\small", r"\caption{Scorecard of the 2018 agenda}", r"\label{tab:agenda}",
         r"\begin{tabularx}{\linewidth}{@{}lYrrrrl@{}}", r"\toprule",
         r"Item & Agenda item & Papers & 2018--20 & 2021--23 & 2024--26 & Rating \\", r"\midrule"]
    for k in SHORT:
        m = items.map(lambda s, k=k: k in s)
        sub = inc[m]
        by = [int((sub.band == b).sum()) for b in "abc"]
        L.append(f"{k} & {SHORT[k]} & {len(sub)} & {by[0]} & {by[1]} & {by[2]} & {RATING[k]} \\\\")
    L += [r"\bottomrule", r"\end{tabularx}", r"\end{table}"]
    open("draft/tab_agenda_body.tex", "w", encoding="utf-8").write("\n".join(L) + "\n")
    a = pd.read_csv("results/audit_tables.csv")
    L = [r"\begin{table}[tbp]", r"\small", r"\caption{Evidence audit of 100 method papers, with 95\% Wilson intervals and counts by period}", r"\label{tab:audit}",
         r"\begin{tabularx}{\linewidth}{@{}p{0.17\linewidth}Yrrlrrr@{}}", r"\toprule",
         r"Field & Item & Papers & \% & 95\% interval & 2018--20 & 2021--23 & 2024--26 \\", r"\midrule"]
    prev = None
    for _, r in a.iterrows():
        g = "" if r.group == prev else esc(r.group)
        prev = r.group
        per = " & ".join(str(r[c]) for c in ("2018-2020", "2021-2023", "2024-2026"))
        L.append(f"{g} & {esc(r['item'])} & {int(r.k)} & {r.pct:.0f} & {r.ci} & {per} \\\\")
    L += [r"\bottomrule", r"\end{tabularx}", r"\end{table}"]
    open("draft/tab_audit_body.tex", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("tables written")


if __name__ == "__main__":
    main()


def diurnal_table():
    rows = []
    names = [("kansal_text", "ewma", "Kansal, text reading (EWMA)"), ("kansal", "ewma", "Kansal, listing reading (EWMA)"),
             ("reactive", "-", "Battery-reactive"), ("rlman", "-", "RLMan (stable reading)"), ("lqtracker", "-", "LQ-Tracker")]
    d = {s: pd.read_csv(f"results/kansal_{s}.csv") for s in ("BMS", "UNLV")}
    L = [r"\begin{table}[tbp]", r"\small", r"\caption{Diurnal managers over 24 settings at the exploration sites (Golden / Las Vegas): throughput as a fraction of the free bound, and downtime}", r"\label{tab:diurnal}",
         r"\begin{tabularx}{\linewidth}{@{}Yccc@{}}", r"\toprule", r"Manager & Median fraction & Worst fraction & Worst downtime \\", r"\midrule"]
    for m, p, label in names:
        cells = []
        for col, fn in (("frac_bound", "median"), ("frac_bound", "min"), ("downtime", "max")):
            v = [getattr(d[s][(d[s].manager == m) & (d[s].predictor == p)][col], fn)() for s in ("BMS", "UNLV")]
            cells.append(f"{v[0]:.2f} / {v[1]:.2f}")
        L.append(f"{label} & {cells[0]} & {cells[1]} & {cells[2]} \\\\")
    L += [r"\bottomrule", r"\end{tabularx}", r"\end{table}"]
    open("draft/tab_diurnal_body.tex", "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    diurnal_table()


def confirm_table():
    def parse(p):
        out = {}
        for l in open(p, encoding="utf-8"):
            if l.startswith("| H") and not l.startswith("| H |"):
                c = [x.strip() for x in l.split("|")]
                out[c[1]] = (c[3], c[-2])
        return out
    reg, sens = parse("results/CONFIRMATION.md"), parse("results/SENS_excl_UAT.md")
    SHORT = {"H1": "No predictor has the lowest one-step error on every trace", "H2": "Perfect prediction adds less than 5\% duty with at least 24 h of storage",
             "H3": "With 2 h of storage, Kansal is down at least 5\% even with perfect prediction, while a no-downtime schedule exists",
             "H4": "Leakage reverses the ranking of the reactive and Kansal managers", "H5": "The two readings of Kansal's algorithm differ by at least 5\%",
             "H6": "The published WCMA error is not reached under its own definition", "H7": "Learning day-ahead prediction changes Kansal's outcomes only slightly",
             "H9": "Small storage defeats LQ-Tracker", "H10": "Leakage defeats LQ-Tracker", "H11": "The best manager depends on the regime",
             "H12": "RLMan's ambiguous line changes downtime by at least 10 points", "H13": "FHC has the best worst day",
             "H14": "Kansal maximises usable energy, with a much lower worst day than FHC", "H15": "LT-ENO stays below 75\% of the bound and wastes at least 10\%",
             "H16": "FHC's published winter scaling does not raise its worst day"}
    L = [r"\begin{table}[tbp]", r"\caption{Confirmation verdicts on six outdoor stations (registered), with the post-hoc analysis excluding the station with an instrument outage}",
         r"\label{tab:confirm}", r"\begin{tabular}{p{0.06\linewidth}p{0.46\linewidth}p{0.14\linewidth}p{0.14\linewidth}p{0.12\linewidth}}", r"\toprule",
         r"Hypothesis & Statement & Registered verdict & Failing stations & Excluding Tucson \\", r"\midrule"]
    names = {"BMS": "Golden", "UNLV": "Las Vegas", "UOSMRL": "Eugene", "ULL": "Lafayette", "UAT": "Tucson", "NELHA": "Kailua-Kona"}
    for h, s in SHORT.items():
        v, f = reg[h]
        f = ", ".join(names.get(x.strip(), x.strip()) for x in f.split(",")) if f not in ("-", "same winner on all outdoor traces") else ("all six" if f.startswith("same") else "none")
        sv = sens[h][0]
        L.append(f"{h} & {s} & {v} & {f} & {sv} \\\\")
    L += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    open("draft/tab_confirm_body.tex", "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    confirm_table()


def final_table():
    def parse(p, idx_fail=-2):
        out = {}
        for l in open(p, encoding="utf-8"):
            if l.startswith("| H") and not l.startswith("| H |"):
                c = [x.strip() for x in l.split("|")]
                out[c[1].split(" ")[0]] = c
        return out
    reg, sens, allt = parse("results/CONFIRMATION.md"), parse("results/SENS_excl_UAT.md"), parse("results/CONFIRMATION_ALL_TRACES.md")
    names = {"BMS": "Golden", "UNLV": "Las Vegas", "UOSMRL": "Eugene", "ULL": "Lafayette", "UAT": "Tucson", "NELHA": "Kailua-Kona"}

    def nice(f):
        if f in ("-", ""):
            return "none"
        if f.startswith("same winner"):
            return "all six outdoor"
        parts = [x.strip().replace("outdoor:", "") for x in f.split(",")]
        out = []
        for x in parts:
            if x.startswith("indoor:") or x.startswith("thermal:"):
                out.append(x.split(":")[0])
            else:
                out.append(names.get(x, x))
        from collections import Counter
        cnt = Counter(out)
        return ", ".join(f"{k}" if v == 1 else f"{k} ({v})" for k, v in cnt.items())
    SHORT = {"H1": ("No predictor has the lowest one-step error on every trace", "all"), "H2": ("Perfect prediction adds less than 5\% duty with at least 24 h of storage", "out"),
             "H3": ("With 2 h of storage, Kansal is down at least 5\% with perfect prediction, while a no-downtime schedule exists", "out"),
             "H4": ("Leakage reverses the ranking of the reactive and Kansal managers", "both"), "H5": ("The two readings of Kansal's algorithm differ by at least 5\%", "all"),
             "H6": ("The published WCMA error is not reached under its own definition", "out"), "H7": ("Learning day-ahead prediction changes Kansal's outcomes only slightly", "all"),
             "H8": ("Indoors, last-slot persistence is within 10\% of the best predictor", "all"), "H9": ("Small storage defeats LQ-Tracker", "out"),
             "H10": ("Leakage defeats LQ-Tracker", "all"), "H11": ("The best manager depends on the regime", "out"),
             "H12": ("RLMan's ambiguous line changes downtime by at least 10 points", "out"), "H13": ("FHC has the best worst day", "out"),
             "H14": ("Kansal maximises usable energy, with a much lower worst day than FHC", "out"), "H15": ("LT-ENO stays below 75\% of the bound and wastes at least 10\%", "out"),
             "H16": ("FHC's published winter scaling does not raise its worst day", "out")}
    L = [r"\begin{table}[tbp]", r"\small", r"\caption{Confirmation verdicts (registered), with the post-hoc analysis excluding the station with an instrument outage}", r"\label{tab:confirm}",
         r"\begin{tabularx}{\linewidth}{@{}lYp{0.1\linewidth}p{0.1\linewidth}p{0.17\linewidth}p{0.1\linewidth}@{}}", r"\toprule",
         r"H & Statement & Traces & Registered verdict & Failing traces & Excluding Tucson \\", r"\midrule"]
    tally = {"reg": 0, "sens": 0}
    for h, (s, scope) in SHORT.items():
        if scope in ("all", "both") and h in allt:
            c = allt[h]
            v, f, n = c[3], c[5], c[4]
            out_ok = scope != "both" or reg[h][3] == "supported"
            v = "supported" if v == "supported" and out_ok else "not supported"
            tr = f"{n} (indoor)" if h == "H8" else f"{n} (all)"
            fail_no_uat = [x for x in f.split(",") if x.strip() not in ("outdoor:UAT", "-", "")]
            if scope == "both":
                fail_no_uat += [x for x in reg[h][-2].split(",") if x.strip() not in ("UAT", "-", "")]
            sv = "supported" if not fail_no_uat and (h != "H1" or v == "supported") else "not supported"
        else:
            c = reg[h]
            v, f, tr = c[3], c[-2], "6 (outdoor)"
            sv = sens[h][3]
        tally["reg"] += v == "supported"
        tally["sens"] += sv == "supported"
        L.append(f"{h} & {s} & {tr} & {v} & {nice(f)} & {sv} \\\\")
    L += [r"\bottomrule", r"\end{tabularx}", r"\end{table}"]
    open("draft/tab_confirm_body.tex", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("supported (registered):", tally["reg"], "of 16; excluding Tucson:", tally["sens"], "of 16")


if __name__ == "__main__":
    final_table()
