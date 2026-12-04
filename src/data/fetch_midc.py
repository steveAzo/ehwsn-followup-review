"""Fetch one year of 1-minute irradiance from an NREL MIDC station, one month at a time, keeping only the
columns needed (time and global horizontal irradiance from the listed instruments).

NREL is now the National Laboratory of the Rockies; the public API host is midcdmz.nlr.gov. The API
redirects to plot.pl?type=raw, which returns CSV.
Usage (from Paper6): python -I src/data/fetch_midc.py BMS 2019
Output: data/midc/<SITE>_<YEAR>.parquet with columns time (local standard time), and one column per kept instrument.
"""
import calendar
import io
import os
import sys
import time
import urllib.request

import pandas as pd

UA = {"User-Agent": "Paper6-litreview/0.1"}
KEEP = ["Global CMP22 (vent/cor) [W/m^2]", "Global CMP22 [W/m^2]", "Global Horiz [W/m^2]", "Global Horizontal [W/m^2]", "Global Horiz (platform) [W/m^2]", "Global LI-200 [W/m^2]", "Global SP-110 [W/m^2]"]


def month(site, y, m):
    last = calendar.monthrange(y, m)[1]
    url = f"https://midcdmz.nlr.gov/apps/data_api.pl?site={site}&begin={y}{m:02d}01&end={y}{m:02d}{last:02d}"
    for attempt in range(4):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600).read()
            break
        except Exception as e:  # noqa: BLE001
            print("retry", m, e, flush=True)
            time.sleep(20 * (attempt + 1))
    else:
        raise RuntimeError(f"failed {site} {y}-{m}")
    cols = pd.read_csv(io.BytesIO(raw), nrows=0).columns
    tcol = next(c for c in cols if c in ("MST", "PST", "CST", "EST", "LST", "HST"))  # local standard time, by station
    keep = [c for c in ["Year", "DOY", tcol] + KEEP if c in cols]
    df = pd.read_csv(io.BytesIO(raw), usecols=keep)
    hh, mm = divmod(df[tcol].astype(int), 100)
    df["time"] = pd.to_datetime(df["Year"].astype(str), format="%Y") + pd.to_timedelta(df["DOY"] - 1, unit="D") \
        + pd.to_timedelta(hh, unit="h") + pd.to_timedelta(mm, unit="min")
    return df.drop(columns=["Year", "DOY", tcol])


def main():
    site, year = sys.argv[1], int(sys.argv[2])
    os.makedirs("data/midc", exist_ok=True)
    if os.path.exists(f"data/midc/{site}_{year}.parquet"):
        print("already exists, skipped:", site, year)
        return
    parts = []
    for m in range(1, 13):
        d = month(site, year, m)
        print(site, year, m, len(d), "rows", flush=True)
        parts.append(d)
    df = pd.concat(parts, ignore_index=True).drop_duplicates("time").sort_values("time")
    out = f"data/midc/{site}_{year}.parquet"
    df.to_parquet(out, index=False)
    print("wrote", out, len(df), "rows; columns", list(df.columns))


if __name__ == "__main__":
    main()
