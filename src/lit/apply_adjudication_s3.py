"""Adjudication of the stream 3 and 4 screening (protocol change 5), under the rules of change 3.

Inputs: papers/screen/stream3_sheet.csv (coder 1, all 588) and papers/screen/coder2_sample_s3.csv (coder 2, blind 88).
Decisions below: the 17 sample disagreements, plus records outside the sample flagged by the same two patterns
(E1 exclusions whose abstract reports a harvester powering a node or sensing system, or a review of self-powered
IoT sensing systems; S3 inclusions whose harvester is only a sensing element with no harvesting-powered node).
Precedents from Stage 2 (docs/ADJUDICATION_SCREENING.md): n 77 and n 418 (component or materials reviews with no node
are E1); n 845 and "Self-powered wireless sensing technologies based on TENG" (reviews of harvesting for IoT
sensing systems are included).
Outputs: papers/screen/screening_final_s3.csv, papers/screen/screening_final_all.csv (Stage 2 + streams 3-4, with a
'stream' column), docs/ADJUDICATION_STREAM3.md.
Usage (from Paper6): python -I src/lit/apply_adjudication_s3.py
"""
import sys

import pandas as pd

D, X = "decision (include/exclude)", "exclusion code (E1-E5)"
E1 = "E1 reading (change 3): a harvester or transducer paper is included only if it powers, or is evaluated with, a sensor node or sensing system"
# n: (decision, code, F1, F2, F3, reason, origin)
ADJ = {
    "26": ("include", "", "S3", "none", "system", "Abstract reports a self-powered braking system and sensor network built on the harvester. " + E1 + "; met.", "sample"),
    "155": ("exclude", "E3", "", "", "", "Review of wearable electronics and photonics; harvesting is one section of many, not the subject (code changed from E1 to E3).", "sample"),
    "233": ("include", "", "S3", "none", "survey", "Review of TENG-powered and self-powered sensor systems for chemical and biological detection; subject is harvesting-powered sensing systems (precedent: Stage 2 TENG wireless-sensing review).", "sample"),
    "252": ("exclude", "X-I3", "", "", "", "Zenodo dataset record, not a peer-reviewed publication (fails I3).", "sample"),
    "275": ("include", "", "S3", "none", "survey", "Review of TENGs supplying energy and sensing for IoT applications (precedent: Stage 2 n 845).", "sample"),
    "292": ("include", "", "S3", "none", "survey", "Title only (Joule perspective); its subject is self-powered sensing systems, which meets I1 and I2.", "sample"),
    "380": ("include", "", "S3", "none", "survey", "Review of TENGs as power supplies and self-powered sensors for smart-city IoT (precedent: Stage 2 n 845).", "sample"),
    "381": ("exclude", "E1", "", "", "", "Title only; subject is a perovskite photovoltaic material, with IoT named as the application. A stated motivation is not sufficient under the E1 reading.", "sample"),
    "402": ("exclude", "X-I1", "", "", "", "The harvesting device is a UAV offloading to LEO-MEC; the IoT sensor devices are not harvesting-powered (fails I1).", "sample"),
    "420": ("exclude", "E1", "", "", "", "Title only; the 'self-powered system' is the hybrid generator itself (harvesting and vibration attenuation); no sensing system named.", "sample"),
    "425": ("exclude", "E1", "", "", "", "The TENG array is the sensing element; the Bluetooth link and robot are not powered by harvested energy.", "sample"),
    "456": ("exclude", "E1", "", "", "", "Title only; subject is a harvester design, with monitoring named as the purpose. A stated motivation is not sufficient under the E1 reading.", "sample"),
    "462": ("exclude", "E1", "", "", "", "Title only; review of TENG harvesting devices and wearable applications (precedent: Stage 2 n 418).", "sample"),
    "492": ("include", "", "S3", "none", "system", "The hydrovoltaic array powers a demonstrated self-powered environment-monitoring system. " + E1 + "; met.", "sample"),
    "494": ("exclude", "E1", "", "", "", "Review of power-conversion circuits for TENGs with no node (precedent: Stage 2 n 77, component review).", "sample"),
    "546": ("exclude", "E1", "", "", "", "Hydrogel TENG used as a motion-sensing element with offline classification; no harvesting-powered node.", "sample"),
    "559": ("include", "", "S3", "C1", "system", "Dual-mode harvester powers a wireless self-powered sensing system deployed trackside; multi-source harvesting addresses C1.", "sample"),
    # outside the sample, flagged by the same patterns
    "27": ("include", "", "S3", "none", "system", "Outside sample. The harvester is shown to operate microsensors and wireless data transmission. " + E1 + "; met.", "flag"),
    "225": ("include", "", "S3", "F3", "survey", "Outside sample. Review of self-powered wireless wearable sensor systems (same basis as n 233).", "flag"),
    "354": ("include", "", "S3", "none", "survey", "Outside sample. Review of self-powered microelectronics based on micro-energy harvesting across 11 application fields (same basis as n 275, n 380).", "flag"),
    "514": ("include", "", "S3", "F3", "system", "Outside sample. The human-motion harvester powers a Bluetooth IoT module for monitoring and wireless transmission. " + E1 + "; met.", "flag"),
    "146": ("exclude", "E1", "", "", "", "Outside sample. The triboelectric textile is the sensing element of a glove interface; no harvesting-powered node (same basis as n 425).", "flag"),
    "322": ("exclude", "E1", "", "", "", "Outside sample. The triboelectric sensor is the sensing element of a neck-motion classifier; no harvesting-powered node (same basis as n 425).", "flag"),
    "331": ("exclude", "E1", "", "", "", "Outside sample. The TENG powers a stopwatch and wristwatch only; no sensor node or sensing system.", "flag"),
    "332": ("exclude", "E1", "", "", "", "Outside sample. Title only; the shoe-floor TENG is the motion-sensing element (same basis as n 425).", "flag"),
    "583": ("exclude", "E1", "", "", "", "Outside sample. The triboelectric webbing is the sensing element of a rehabilitation classifier; no harvesting-powered node (same basis as n 425).", "flag"),
}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = pd.read_csv("papers/screen/stream3_sheet.csv", dtype=str, keep_default_na=False)
    b = pd.read_csv("papers/screen/coder2_sample_s3.csv", dtype=str, keep_default_na=False)
    a["adjudication"], a["adjudication_reason"] = "", ""
    rows = []
    for n, (dec, code, f1, f2, f3, why, origin) in ADJ.items():
        i = a.index[a.n == n][0]
        old = f"{a.at[i, D]} {a.at[i, X]}".strip()
        c2 = b[b.n == n]
        c2s = f"{c2.iloc[0][D]} {c2.iloc[0][X]}".strip() if len(c2) else "-"
        a.at[i, D], a.at[i, X] = dec, code
        if dec == "include":
            a.at[i, "F1 section"], a.at[i, "F2 agenda items"], a.at[i, "F3 contribution type"] = f1, f2, f3
        else:
            for c in ("F1 section", "F2 agenda items", "F2 quote", "F3 contribution type"):
                a.at[i, c] = ""
        a.at[i, "adjudication"], a.at[i, "adjudication_reason"] = f"{dec} {code}".strip(), why
        rows.append((int(n), a.at[i, "title"][:90], old, c2s, f"{dec} {code}".strip(), why))
    a.to_csv("papers/screen/screening_final_s3.csv", index=False)
    s12 = pd.read_csv("papers/screen/screening_final.csv", dtype=str, keep_default_na=False)
    s12["stream"] = "S1-2"
    a2 = a.drop(columns=["notes"])
    allf = pd.concat([s12, a2], ignore_index=True)
    allf.to_csv("papers/screen/screening_final_all.csv", index=False)
    with open("docs/ADJUDICATION_STREAM3.md", "w", encoding="utf-8") as fh:
        fh.write("# Adjudication of the stream 3 and 4 screening (protocol change 5)\n\n")
        fh.write("Rules: the written criteria (docs/PART1_PROTOCOL.md, Section 3) with the E1 reading of change 3; the record's title and abstract; the Stage 2 precedents (docs/ADJUDICATION_SCREENING.md). Reliability statistics (results/screen_agreement_s3.txt) are those computed before adjudication.\n\n")
        fh.write("Sample: 17 disagreements in the blind 88-record sample. Outside the sample, coder 1's records were checked for the two patterns behind most disagreements: 45 E1 exclusions whose abstract mentions a self-powered or wireless node or sensing system, or that are reviews mentioning IoT or sensors, and 30 S3 inclusions whose abstract names no node, radio, or network term. Each flagged record was read; 9 decisions changed (listed below), and the other 66 stand.\n\n")
        fh.write("| n | Title | Coder 1 | Coder 2 | Decision | Reason |\n|---|---|---|---|---|---|\n")
        for r in sorted(rows):
            fh.write("| " + " | ".join(str(x).replace("|", "/") for x in r) + " |\n")
    inc = a[a[D] == "include"]
    print("stream 3-4 final: include", len(inc), "exclude", (a[D] == "exclude").sum())
    print("combined included", (allf[D] == "include").sum())


if __name__ == "__main__":
    main()
