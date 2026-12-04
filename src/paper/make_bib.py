"""Build draft/refs.bib from DOIs (doi.org BibTeX content negotiation); rekey entries to the citation keys used.
Prints first author and year per key so mismatched keys can be caught. Usage (from Paper6): python -I src/paper/make_bib.py
"""
import re
import sys
import time
import urllib.request

KEYS = {"AduManu2018": "10.1145/3183338", "Sigrist2019": "10.1145/3359427.3361910", "Sobral2021": "10.1145/3485730.3494111",
        "Kansal2007": "10.1145/1274858.1274870", "Piorno2009": "10.1109/wirelessvitae.2009.5172412", "Cammarano2012": "10.1109/mass.2012.6502504",
        "Vigorito2007": "10.1109/sahcn.2007.4292814", "Aoudia2018": "10.1109/tgcn.2018.2801725", "Buchli2014": "10.1145/2668332.2668333",
        "Ahmed2019": "10.1145/3317679", "Sanislav2021": "10.1109/access.2021.3064066", "Williams2021": "10.1109/access.2021.3083697",
        "Singh2020": "10.1002/er.5816", "Ma2019": "10.1109/comst.2019.2962526", "Sah2020": "10.1016/j.inffus.2020.07.005",
        "Cai2022": "10.1109/jiot.2022.3222386", "Kaswan2022": "10.1109/comst.2022.3189387", "Sandhu2021": "10.1109/jiot.2021.3086186",
        "Yuan2023": "10.3390/electronics12204304", "Avila2024": "10.1016/j.esr.2024.101617", "Ijemaru2022": "10.1177/15501477211067740",
        "Li2026": "10.1109/jiot.2026.3718732", "Engmann2018": "10.1155/2018/8035065", "Calautit2021": "10.1016/j.rser.2021.111230",
        "Bergonzini2010": "10.1016/j.mejo.2010.05.003", "Muhammad2017": "10.1155/2017/6928325", "Stricker2022": "10.1049/cdt2.12042"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    out = []
    for key, doi in KEYS.items():
        req = urllib.request.Request(f"https://doi.org/{doi}", headers={"Accept": "application/x-bibtex", "User-Agent": "Paper6-litreview/0.1"})
        try:
            b = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace").strip()
        except Exception as e:  # noqa: BLE001
            print("FAIL", key, doi, e)
            continue
        b = b.replace("&amp;", "\&")
        b = re.sub(r"^@(\w+)\{[^,]*,", lambda m: f"@{m.group(1)}{{{key},", b, count=1)
        au = re.search(r"author\s*=\s*\{([^,}]*)", b)
        yr = re.search(r"year\s*=\s*\{?(\d{4})", b)
        print(f"{key:15s} {au.group(1).strip() if au else '?':25s} {yr.group(1) if yr else '?'}")
        out.append(b)
        time.sleep(0.5)
    open("draft/refs.bib", "w", encoding="utf-8").write("\n\n".join(out) + "\n")


if __name__ == "__main__":
    main()
