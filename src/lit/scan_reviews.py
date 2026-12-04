"""Scan competing reviews: size, reference count, section headings, and indicator counts.
Usage (from Paper6/papers): python -I ../src/lit/scan_reviews.py > ../docs/competitor_scan.txt
"""
import glob
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
IDS = {"W2996943723": "Ma 2019 COMST", "W3040978956": "Sah 2020 InfFus", "W3087189867": "Singh 2020 IJER",
       "W3164514091": "Williams 2021 Access", "W3134151912": "Sanislav 2021 Access", "W4405778143": "Avila 2024 ESR SLR",
       "W4312269655": "Cai 2022 IoT-J battery-free", "W4285230097": "Kaswan 2022 COMST WRSN", "W3026224693": "Zeadally 2020 RSER",
       "W4389052496": "Aldin 2023 SensIntl", "W4313287921": "Evangelakos 2022 JLPEA", "W4387744340": "Yuan 2023 prediction SMS",
       "W2765542374": "Muhammad 2017 prediction eval", "W3167838795": "IoT-J 2021 task scheduling", "W2883760536": "Sensors 2018 env WSN",
       "W3118250298": "Sensors 2021 energy-aware design", "W3157699953": "Sensors 2021 MAC", "W3164844189": "RSER 2021 low power EH",
       "W4400485571": "Sensors 2024 ultra-low power", "W4392023567": "CACM 2024 batteryless"}
IND = {"adu-manu": r"adu-manu", "we simulate/implement/measure": r"we (simulat|implement|experiment|evaluat|measur|benchmark)",
       "dataset/trace": r"dataset|traces?\b", "prediction": r"energy prediction|predict", "future dir": r"future (research|direction)",
       "systematic": r"prisma|systematic|inclusion criteria"}
for wid, name in IDS.items():
    fs = glob.glob(f"txt/*_{wid}.txt")
    if not fs:
        print("##", name, "NO TEXT")
        continue
    t = open(fs[0], encoding="utf-8").read()
    low, L, heads = t.lower(), t.split("\n"), []
    for i, line in enumerate(L[:-1]):
        s = line.strip()
        if re.fullmatch(r"(\d{1,2}(\.\d{1,2})?)\.?\s+([A-Z][^.]{3,80})", s) and len(s) < 90:
            heads.append(s)
        elif re.fullmatch(r"\d{1,2}(\.\d{1,2})?\.?", s) and L[i + 1][:1].isupper() and len(L[i + 1]) < 80:
            heads.append(s + " " + L[i + 1].strip())
        elif re.fullmatch(r"[IVX]{1,5}\.\s+[A-Z][A-Z \-,&]{3,70}", s):
            heads.append(s)
    ind = {k: len(re.findall(v, low)) for k, v in IND.items()}
    print("##", name, "| words", len(t.split()), "| [n] refs", len(re.findall(r"\n\[\d{1,3}\]", t)), "|", ind)
    for h in heads[:45]:
        print("   ", h[:90])
