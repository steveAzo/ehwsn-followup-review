"""Release copies of the harvesting traces (revision 1, 2026-12-04).

1. data/slots/<trace>.csv.gz: 30-minute slot energy of every trace used in Part II, as the evaluation code builds it
   (outdoor: J/m^2 per slot from global horizontal irradiance, local standard time; indoor and thermal: J per slot of
   harvested power), one row per day, with a gap flag (1 if a gap longer than 30 minutes remained after interpolation).
2. data/CHECKSUMS.sha256: SHA-256 of every processed 1-minute file (data/midc, data/indoor, data/thermal), so that a
   fresh download with src/data/fetch_*.py can be checked against the files used.
Sources and licences: NREL MIDC (public, with acknowledgement); ETH Zurich indoor traces, doi 10.5281/zenodo.3363925
(CC BY 4.0); University of Virginia thermoelectric profiles, doi 10.18130/V3/M9CP9C (CC0 1.0).
Usage (from Paper6): python -I -W ignore src/data/export_release.py
"""
import glob
import hashlib
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "eval"))
from confirm_other import load as load_other  # noqa: E402
from pilot import slot_energy  # noqa: E402

YEARS = {"BMS": range(2015, 2024), "UNLV": range(2015, 2024)}
SITES = ["BMS", "UNLV", "UOSMRL", "ULL", "UAT", "NELHA"]


def write(name, E, starts, gaps):
    df = pd.DataFrame(np.round(E, 4), columns=[f"s{i:02d}" for i in range(E.shape[1])])
    df.insert(0, "gap", gaps.astype(int))
    df.insert(0, "date", [s.date().isoformat() for s in starts])
    os.makedirs("data/slots", exist_ok=True)
    df.to_csv(f"data/slots/{name}.csv.gz", index=False, compression="gzip")
    print("wrote", name, len(df))


def main():
    for site in SITES:
        for y in YEARS.get(site, range(2020, 2024)):
            if os.path.exists(f"data/midc/{site}_{y}.parquet"):
                E, starts, gaps, _ = slot_energy([y], site)
                write(f"outdoor_{site}_{y}", E, starts, gaps)
    for kind in ("indoor", "thermal"):
        for f in sorted(glob.glob(f"data/{kind}/*.parquet")):
            name = os.path.basename(f)[:-8]
            E, starts, gaps = load_other(kind, name)
            write(f"{kind}_{name}", E, starts, gaps)
    lines = []
    for f in sorted(glob.glob("data/midc/*.parquet") + glob.glob("data/indoor/*.parquet") + glob.glob("data/thermal/*.parquet")):
        lines.append(f"{hashlib.sha256(open(f, 'rb').read()).hexdigest()}  {f.replace(os.sep, '/')}")
    open("data/CHECKSUMS.sha256", "w").write("\n".join(lines) + "\n")
    print("wrote data/CHECKSUMS.sha256", len(lines))


if __name__ == "__main__":
    main()
