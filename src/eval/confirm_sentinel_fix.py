"""Sensitivity run: the frozen confirmation pipeline with MIDC missing-value sentinels read correctly.

Found after the first confirmation run: MIDC writes missing irradiance as -7999 or -99999 (and the UAT 2022 platform
sensor also logged impossible values down to about -1,170 W/m^2). The frozen loader clips negatives to zero, which turns
outages into real zero-sun periods (UAT 2022: 105 zero days). Here every GHI value below -50 W/m^2 is set to missing on
load; everything else (code, completeness rule, tests) is the frozen pipeline, unchanged. The frozen run's verdicts are
reported as registered; this run is reported beside them as a disclosed correction.
Usage (from Paper6): python -I -W ignore src/eval/confirm_sentinel_fix.py SITE
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_read = pd.read_parquet
GHI = ["Global CMP22 (vent/cor) [W/m^2]", "Global CMP22 [W/m^2]", "Global Horiz [W/m^2]", "Global Horizontal [W/m^2]", "Global Horiz (platform) [W/m^2]"]


def read_clean(path, *a, **k):
    df = _read(path, *a, **k)
    if "midc" in str(path).replace("\\", "/"):
        for c in GHI:
            if c in df.columns:
                df.loc[df[c] < -50, c] = np.nan
    return df


pd.read_parquet = read_clean  # noqa: E305 - must precede the pipeline imports
import confirm  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    site = sys.argv[1]
    odir = "results/confirm_sentinel_fixed"
    os.makedirs(odir, exist_ok=True)
    out = {"site": site, "sentinel_fixed": True, "completeness": {y: confirm.year_ok(site, y) for y in (2020, 2021, 2022, 2023)}}
    ok = {y: v[0] for y, v in out["completeness"].items()}
    print(site, out["completeness"], flush=True)
    if ok[2021] and ok[2022]:
        confirm.diurnal(site, out, 2021, 2022)
    else:
        out["diurnal_skipped"] = "completeness rule"
    if all(ok.values()):
        confirm.seasonal(site, out, 2020, (2021, 2022, 2023))
    else:
        out["seasonal_skipped"] = "completeness rule"
    json.dump(out, open(f"{odir}/{site}.json", "w"), default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o), indent=1)
    print("written", site)


if __name__ == "__main__":
    main()
