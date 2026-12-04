"""Thermal harvesting traces (Sobral et al., SenSys DATA 2021; UVA LibraData doi 10.18130/V3/M9CP9C), computed_dataset.

Per deployment: download the .h5 (pandas fixed format, read with h5py), take 'teg_mpp_uw' (TEG maximum power point,
microwatts), mask samples flagged 'flag_thermocouple_invalid' or 'flag_teg_disconnected', average to 1 minute,
save data/thermal/<name>.parquet (time, power_uw), delete the .h5. Resumable.
Usage (from Paper6): python -I src/data/fetch_thermal.py
"""
import os
import sys
import urllib.request

import h5py
import numpy as np
import pandas as pd

UA = {"User-Agent": "Paper6-litreview/0.1"}
FILES = {"TP001_env1": 36359, "TP001_env2": 36367, "TP002_env1": 36363, "TP002_env2": 36362, "TP003_env1": 36368,
         "TP003_env2": 36361, "TP004_env1": 36364, "TP004_env2": 36360, "TP005_env1": 36370, "TP006_env1": 36369,
         "TP007_env1": 36371, "TP007_env2": 36365, "TP008_env1": 36357, "TP008_env2": 36356, "TP009_env1": 36366,
         "TP010_env1": 36358}


def reduce(path, name):
    with h5py.File(path, "r") as f:
        g = f[name]
        t = pd.to_datetime(g["axis1"][:])
        items0 = [x.decode() for x in g["block0_items"][:]]
        v0 = g["block0_values"][:, items0.index("teg_mpp_uw")]
        items1 = [x.decode() for x in g["block1_items"][:]]
        flags = g["block1_values"][:]
    bad = np.zeros(len(v0), bool)
    for k in ("flag_thermocouple_invalid", "flag_teg_disconnected"):
        if k in items1:
            bad |= flags[:, items1.index(k)].astype(bool)
    s = pd.Series(np.where(bad, np.nan, v0), index=t).sort_index()
    m = s.resample("1min").mean()
    return pd.DataFrame({"time": m.index, "power_uw": m.to_numpy()}), float(bad.mean()), len(s)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs("data/thermal", exist_ok=True)
    os.makedirs("data/raw_thermal", exist_ok=True)
    for name, fid in FILES.items():
        out = f"data/thermal/{name}.parquet"
        if os.path.exists(out):
            print("have", name, flush=True)
            continue
        raw = f"data/raw_thermal/{name}.h5"
        if not os.path.exists(raw):
            req = urllib.request.Request(f"https://dataverse.lib.virginia.edu/api/access/datafile/{fid}", headers=UA)
            with urllib.request.urlopen(req, timeout=3600) as r, open(raw, "wb") as fh:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    fh.write(b)
        df, badshare, n = reduce(raw, name)
        df.to_parquet(out, index=False)
        os.remove(raw)
        span = (df.time.iloc[-1] - df.time.iloc[0]).total_seconds() / 86400
        print(f"{name}: {n} samples, {span:.1f} days, flagged {badshare:.3f}, mean {np.nanmean(df.power_uw):.1f} uW", flush=True)


if __name__ == "__main__":
    main()
