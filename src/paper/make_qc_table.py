"""Appendix table of the trace quality control (src/eval/trace_qc.py) for the traces used in the confirmation.

Writes draft/tab_qc_body.tex (a longtable). Usage (from Paper6): python -I -W ignore src/paper/make_qc_table.py
"""
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "eval"))
from trace_qc import STATIONS, other, outdoor  # noqa: E402

NAMES = {"BMS": "Golden", "UNLV": "Las Vegas", "UOSMRL": "Eugene", "ULL": "Lafayette", "UAT": "Tucson", "NELHA": "Kailua-Kona"}


def yes(b):
    return "yes" if b else "no"


def main():
    rows = []
    for site in STATIONS:
        for y in range(2020, 2024):
            r = outdoor(site, y)
            rows.append(f"{NAMES[site]} & {y} & {100 * r['missing']:.1f} & {r['impossible']:,} & {r['flat_day_h']:.1f} & {r['dark_run']} & "
                        f"{r['noon_shift_min']} & {yes(r['flag'])} \\\\")
    used = []
    for f in sorted(os.listdir("results/confirm_other")):
        j = json.load(open(f"results/confirm_other/{f}"))
        if "skipped" not in j:
            used.append((j["kind"], j["name"]))
    orows = []
    for kind, name in used:
        r = other(kind, name)
        orows.append(f"{kind.capitalize()} {name.replace('_', ' ')} & {r['days']:.0f} & {100 * r['missing']:.1f} & {r['flat_h']:.1f} & "
                     f"{r['zero_run_d']:.1f} & {100 * r['spike_energy']:.1f} & {yes(r['flag'])} \\\\")
    out = [r"\begin{longtable}{@{}llrrrrrl@{}}",
           r"\caption{Quality control of the outdoor station-years used in the confirmation (2020 for calibration only). Missing: share of minutes without a value; out of limits: daytime minutes outside the BSRN physically possible limits; flat: daytime hours in runs of 60 or more identical minutes; dark run: longest run of days below 3\% of the clear-sky irradiation; timing: offset of the midpoint between sunrise and sunset crossings from the solar position (minutes).}\label{tab:qc}\\",
           r"\toprule Station & Year & Missing (\%) & Out of limits & Flat (h) & Dark run (d) & Timing & Flagged \\ \midrule \endfirsthead",
           r"\toprule Station & Year & Missing (\%) & Out of limits & Flat (h) & Dark run (d) & Timing & Flagged \\ \midrule \endhead",
           *rows, r"\bottomrule", r"\end{longtable}",
           r"\begin{longtable}{@{}lrrrrrl@{}}",
           r"\caption{Quality control of the indoor and thermal traces used in the confirmation. Flat: hours in runs of 6 hours or more of an identical value above 1\% of the 99th percentile; zero run: longest run of zero or missing harvest; spike energy: share of the trace's energy in minutes above ten times its 99.9th percentile.}\label{tab:qc2}\\",
           r"\toprule Trace & Days & Missing (\%) & Flat (h) & Zero run (d) & Spike energy (\%) & Flagged \\ \midrule \endfirsthead",
           *orows, r"\bottomrule", r"\end{longtable}"]
    open("draft/tab_qc_body.tex", "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("wrote draft/tab_qc_body.tex", len(rows), len(orows))


if __name__ == "__main__":
    main()
