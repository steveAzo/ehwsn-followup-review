"""Fetch the original papers of the predictors and energy managers to be implemented (Part II).
Open-access routes only (OpenAlex locations, Unpaywall, Europe PMC, PMC open data, Semantic Scholar, arXiv).
Saves to papers/pdf/METHOD_<key>.pdf and prints what is still missing.
Usage (from Paper6/papers): python -I ../src/lit/fetch_methods.py
"""
import json
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_corpus import arxiv, candidates, get, try_pdf  # noqa: E402
from retry_corpus import pmc_pdf, s2_pdf  # noqa: E402

METHODS = [  # key, DOI, title
    ("Kansal2007_PowerMgmt_TECS", "10.1145/1274858.1274870", "Power management in energy harvesting sensor networks"),
    ("Piorno2009_WCMA_VITAE", "10.1109/wirelessvitae.2009.5172412", "Prediction and management in energy harvested wireless sensor nodes"),
    ("Cammarano2012_ProEnergy_MASS", "10.1109/mass.2012.6502504", "Pro-Energy: A novel energy prediction model for solar and wind energy-harvesting wireless sensor networks"),
    ("Cammarano2016_ProEnergyVLT_SensorsJ", "10.1109/jsen.2016.2587220", "Online Energy Harvesting Prediction in Environmentally Powered Wireless Sensor Networks"),
    ("Bergonzini2010_Comparison_MEJ", "10.1016/j.mejo.2010.05.003", "Comparison of energy intake prediction algorithms for systems powered by photovoltaic harvesters"),
    ("ASIM2015_ENSsys", "10.1145/2820645.2820646", "ASIM: Solar Energy Availability Model for Wireless Sensor Networks"),
    ("Buchli2014_LTENO_SenSys", "10.1145/2668332.2668333", "Dynamic power management for long-term energy neutral operation of solar energy harvesting systems"),
    ("Ahmed2019_OPT_TECS", "10.1145/3317679", "Optimal Power Management with Guaranteed Minimum Energy Utilization for Solar Energy Harvesting Systems"),
    ("Stricker2020_Robustness_ENSsys", "10.1145/3417308.3430264", "Analysing and Improving Robustness of Predictive Energy Harvesting Systems"),
    ("Stricker2022_RandomForest_MECO", "10.1109/meco55406.2022.9797188", "Accurate Onboard Predictions for Indoor Energy Harvesting using Random Forests"),
    ("Kansal2004_Tasking_SIGMETRICS", "10.1145/1005686.1005714", "Performance aware tasking for environmentally powered sensor networks"),
    ("Kansal2005_DistributedENO_eScholarship", "", "Distributed Energy Harvesting for Energy Neutral Sensor Networks"),
    ("Ahmed2019_OPT_ETHreport", "10.1109/dcoss.2015.9", "Optimal Power Management with Guaranteed Minimum Energy Utilization for Solar Energy Harvesting Systems"),
    ("Zhang2014_InNetworkSolarPrediction_TOSN", "10.1145/2629593", "In-Network Distributed Solar Current Prediction"),
]
KNOWN = {  # open copies found in OpenAlex search hits
    "Kansal2004_Tasking_SIGMETRICS": "https://escholarship.org/content/qt0zw6q9jf/qt0zw6q9jf.pdf?t=krnhz9",
    "Kansal2005_DistributedENO_eScholarship": "https://escholarship.org/content/qt96j1w5jc/qt96j1w5jc.pdf?t=krnhs0",
    "Zhang2014_InNetworkSolarPrediction_TOSN": "https://arxiv.org/pdf/1410.7367",
}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    missing = []
    for key, doi, title in METHODS:
        path = f"pdf/METHOD_{key}.pdf"
        if os.path.exists(path):
            print("have", key)
            continue
        rec = {"oa_pdf": KNOWN.get(key, ""), "doi": doi, "title": title}
        locs = []
        try:
            if not doi:
                raise ValueError
            w = json.loads(get(f"https://api.openalex.org/works/https://doi.org/{urllib.parse.quote(doi)}?select=locations,title", 30))
            locs = [loc["pdf_url"] for loc in w.get("locations") or [] if loc.get("pdf_url")]
            rec["title"] = w.get("title") or title
        except Exception:  # noqa: BLE001
            locs = []
        urls = ([rec["oa_pdf"]] if rec["oa_pdf"] else []) + locs + (candidates(rec) + pmc_pdf(doi) + s2_pdf(doi) if doi else [])
        ok = next((u for u in dict.fromkeys(urls) if "mdpi.com" not in u and try_pdf(u, path)), None)
        if not ok:
            u = arxiv(rec["title"])
            ok = u if u and try_pdf(u, path) else None
        print("OK  " if ok else "MISS", key, ok or "")
        if not ok:
            missing.append((key, doi, rec["title"]))
    print("\nmissing:")
    for m in missing:
        print(" | ".join(m))


if __name__ == "__main__":
    main()
