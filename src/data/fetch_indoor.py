"""ETH Zurich indoor solar harvesting traces (Sigrist et al., DATA 2019; Zenodo 10.5281/zenodo.3363925).

The processed data are one 32.5 GB tar. This script reads only the 512-byte tar headers with HTTP range requests to
find each member's offset, then downloads only the posNN_power_relative.h5 members (about 3 GB each), one at a time,
reduces each to 1-minute mean harvesting power, saves data/indoor/<pos>.parquet, and deletes the raw member.
Usage (from Paper6): python -I src/data/fetch_indoor.py [--list]
"""
import os
import sys
import urllib.request

import h5py
import numpy as np
import pandas as pd

URL = "https://zenodo.org/records/3363925/files/2019_08_processed.tar?download=1"
UA = {"User-Agent": "Paper6-litreview/0.1"}


def rng(a, b):
    req = urllib.request.Request(URL, headers={**UA, "Range": f"bytes={a}-{b}"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return r.read()


def members():
    off, out, longname = 0, [], None
    while True:
        h = rng(off, off + 511)
        if len(h) < 512 or h == b"\0" * 512:
            break
        name = h[0:100].rstrip(b"\0").decode()
        size = int(h[124:136].rstrip(b"\0 ").decode() or "0", 8)
        typ = h[156:157]
        if typ == b"L":  # GNU long name: the next block holds the real name
            longname = rng(off + 512, off + 512 + size - 1).rstrip(b"\0").decode()
        else:
            out.append((longname or name, off + 512, size, typ.decode()))
            longname = None
        off += 512 + ((size + 511) // 512) * 512
    return out


def download(name, start, size, path, threads=8, chunk=32 << 20):
    """Parallel range download of one tar member into path; resumes from the bytes already on disk."""
    from concurrent.futures import ThreadPoolExecutor
    have = os.path.getsize(path) if os.path.exists(path) else 0
    have = (have // chunk) * chunk  # keep only whole chunks of a partial file
    with open(path, "ab" if have else "wb") as fh:
        fh.truncate(have)
    with open(path, "r+b") as fh:
        fh.truncate(size)
    offsets = list(range(have, size, chunk))

    def get(off):
        b = min(size, off + chunk) - 1
        for attempt in range(6):
            try:
                data = rng(start + off, start + b)
                if len(data) == b - off + 1:
                    break
            except Exception:  # noqa: BLE001
                if attempt == 5:
                    raise
        with open(path, "r+b") as f:
            f.seek(off)
            f.write(data)
        return off

    with ThreadPoolExecutor(threads) as ex:
        for i, _ in enumerate(ex.map(get, offsets)):
            if i % 20 == 0:
                print(f"  {name}: {(have + (i + 1) * chunk) / size:.0%}", flush=True)


def reduce(path):
    """Battery-side harvesting power P = V_bat * I_bat (battery held at 4.2 V by the converter; negative values,
    i.e. quiescent draw, clipped to 0), averaged to 1 minute; read in chunks (files exceed the PC's RAM)."""
    parts = []
    with h5py.File(path, "r") as f:
        g = f["dataset"]
        items = [x.decode() for x in g["block0_items"][:]]
        iv, ii = items.index("V_bat"), items.index("I_bat")
        n = g["axis1"].shape[0]
        for a in range(0, n, 4_000_000):
            b = min(n, a + 4_000_000)
            ts = g["axis1"][a:b]
            v = g["block0_values"][a:b]
            p = np.clip(v[:, iv] * v[:, ii], 0, None)
            minute = ts // 60_000_000_000
            df = pd.DataFrame({"m": minute, "p": p}).groupby("m").p.agg(["sum", "count"])
            parts.append(df)
    s = pd.concat(parts).groupby(level=0).sum()
    out = pd.DataFrame({"time": pd.to_datetime(s.index * 60_000_000_000), "power_w": (s["sum"] / s["count"]).to_numpy()})
    return out, n


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ms = members()
    for m in ms:
        print(f"{m[0]}  offset {m[1]}  size {m[2] / 1e9:.2f} GB  type {m[3]}", flush=True)
    if "--list" in sys.argv:
        return
    os.makedirs("data/indoor", exist_ok=True)
    os.makedirs("data/raw_indoor", exist_ok=True)
    for name, start, size, typ in ms:
        if not name.endswith("_power_relative.h5"):
            continue
        pos = os.path.basename(name).split("_")[0]
        out = f"data/indoor/{pos}.parquet"
        if os.path.exists(out):
            print("have", pos, flush=True)
            continue
        raw = f"data/raw_indoor/{pos}.h5"
        if not os.path.exists(raw + '.done'):
            download(name, start, size, raw)
            open(raw + '.done', 'w').close()
        df, n = reduce(raw)
        df.to_parquet(out, index=False)
        os.remove(raw)
        os.remove(raw + '.done')
        span = (df.time.iloc[-1] - df.time.iloc[0]).total_seconds() / 86400
        print(f"{pos}: {n} samples, {span:.1f} days, {df.time.iloc[0]} to {df.time.iloc[-1]}, mean {df.power_w.mean() * 1e6:.1f} uW", flush=True)


if __name__ == "__main__":
    main()
