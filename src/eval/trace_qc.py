"""Quality control of every harvesting trace used in Part II (post hoc; revision 1, 2026-12-04).

The registered completeness rule only finds missing samples. This script applies a general set of plausibility checks to
the processed 1-minute traces, flags problems, and changes nothing. It is not part of the frozen confirmation code.

Outdoor irradiance (NREL MIDC, local standard time), per station-year, following the BSRN quality-control limits
(Long and Shi 2008) where they apply:
  missing        share of minutes without a value
  impossible     daytime minutes outside the BSRN physically possible limits (GHI < -4 or > 1.5 S0 mu^1.2 + 100 W/m^2)
  night_offset   night minutes below -4 W/m^2 (thermopile offset; removed by clipping at zero before use)
  rare           minutes outside the BSRN extremely rare limits (GHI < -2 or > 1.2 S0 mu^1.2 + 50 W/m^2), daytime only
  flat_day_h     hours of daytime (sun elevation > 10 deg) in runs of 60 or more identical minutes
  dark_days      days whose daily irradiation is below 3% of the clear-sky value (heavy overcast stays above about 5-10%)
  dark_run       longest run of consecutive dark days
  noon_shift_min median over days of the midpoint between the first and last minute above 50 W/m^2, minus the
                 midpoint of the same crossings of the clear-sky curve (minutes; detects clock errors, robust to clouds)
Indoor power (ETH) and thermal power (UVA), per trace:
  missing, negative share, flat_h (hours in runs of 6 h or more of an identical value above 1% of the 99th percentile),
  zero_run_d (longest run of zero or missing harvest, days), spike (minutes above 10 x the 99.9th percentile) and
  spike_energy (share of the trace's energy in those minutes).
A trace is flagged if: dark_run >= 3, flat_day_h >= 24, impossible >= 60, |noon_shift_min| >= 30 (outdoor);
flat_h >= 24 or spike_energy >= 1% (indoor, thermal). Missing data are handled by the registered completeness rule.
Thresholds are fixed here before the script was first run; results/TRACE_QC.md records the output.
Usage (from Paper6): python -I -W ignore src/eval/trace_qc.py > results/TRACE_QC.md
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pilot import GHI_COLS  # noqa: E402

# latitude, longitude (deg east), offset of local standard time from UTC (h)
STATIONS = {"BMS": (39.742, -105.178, -7), "UNLV": (36.107, -115.141, -8), "UOSMRL": (44.047, -123.074, -8),
            "ULL": (30.206, -92.022, -6), "UAT": (32.230, -110.955, -7), "NELHA": (19.728, -156.060, -10)}
YEARS = {"BMS": range(2015, 2024), "UNLV": range(2015, 2024)}
S0 = 1361.0


def sun_mu(t, lat, lon, tz):
    """Cosine of the solar zenith angle at local standard times t (NOAA approximation)."""
    doy = t.dayofyear.to_numpy()
    hr = t.hour.to_numpy() + t.minute.to_numpy() / 60
    g = 2 * np.pi / 365 * (doy - 1 + (hr - 12) / 24)
    eqt = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g) - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
    dec = 0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g) + 0.000907 * np.sin(2 * g) \
        - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g)
    tst = hr * 60 + eqt + 4 * lon - 60 * tz
    ha = np.radians(tst / 4 - 180)
    la = np.radians(lat)
    return np.sin(la) * np.sin(dec) + np.cos(la) * np.cos(dec) * np.cos(ha)


def runs(mask):
    """Lengths of runs of True in a boolean array."""
    m = np.concatenate([[False], mask, [False]]).astype(int)
    d = np.diff(m)
    return np.flatnonzero(d == -1) - np.flatnonzero(d == 1)


def outdoor(site, year):
    lat, lon, tz = STATIONS[site]
    df = pd.read_parquet(f"data/midc/{site}_{year}.parquet")
    col = next(c for c in GHI_COLS if c in df.columns)
    s = df.set_index("time")[col]
    s = s[~s.index.duplicated()].reindex(pd.date_range(f"{year}-01-01", f"{year}-12-31 23:59", freq="1min"))
    g = s.to_numpy(dtype=float)
    mu = sun_mu(s.index, lat, lon, tz)
    mu0 = np.clip(mu, 0, None)
    day = mu > np.sin(np.radians(10))
    ok = np.isfinite(g)
    out = {"site": site, "year": year, "missing": 1 - ok.mean()}
    out["impossible"] = int((ok & day & ((g < -4) | (g > 1.5 * S0 * mu0 ** 1.2 + 100))).sum())
    out["night_offset"] = int((ok & (mu <= 0) & (g < -4)).sum())
    out["rare"] = int((ok & day & ((g < -2) | (g > 1.2 * S0 * mu0 ** 1.2 + 50))).sum())
    # flat lines in daytime: identical consecutive values
    same = np.zeros_like(ok)
    same[1:] = ok[1:] & ok[:-1] & (g[1:] == g[:-1])
    flat = 0
    m = np.concatenate([[False], same, [False]]).astype(int)
    st, en = np.flatnonzero(np.diff(m) == 1), np.flatnonzero(np.diff(m) == -1)
    for a, b in zip(st, en):
        if b - a + 1 >= 60:
            flat += int(day[max(a - 1, 0):b].sum())
    out["flat_day_h"] = flat / 60
    # daily irradiation against clear sky (Haurwitz clear-sky GHI)
    cs = np.where(mu0 > 0, 1098 * mu0 * np.exp(-0.057 / np.maximum(mu0, 1e-3)), 0.0)
    gi = np.where(ok, np.clip(g, 0, None), np.nan)
    dfd = pd.DataFrame({"g": gi, "cs": cs}, index=s.index).resample("D").agg({"g": "mean", "cs": "mean"})
    k = (dfd["g"] / dfd["cs"]).to_numpy()
    dark = np.isfinite(k) & (k < 0.03)
    out["dark_days"] = int(dark.sum())
    r = runs(dark)
    out["dark_run"] = int(r.max()) if len(r) else 0
    if len(r) and r.max() >= 3:
        i = np.flatnonzero(dark)
        out["dark_first"] = str(dfd.index[i[0]].date())
    # timing: midpoint of the 50 W/m^2 crossings against the same midpoint of the clear-sky curve
    mins = s.index.hour * 60 + s.index.minute
    dd = pd.DataFrame({"m": mins, "up": gi > 50, "cs": cs > 50, "d": s.index.normalize()})
    obs = dd[dd["up"]].groupby("d")["m"].agg(["min", "max"])
    ref = dd[dd["cs"]].groupby("d")["m"].agg(["min", "max"])
    both = obs.join(ref, rsuffix="_cs", how="inner")
    both = both[(both["max"] - both["min"]) > 0.6 * (both["max_cs"] - both["min_cs"])]  # days with sun at both ends
    out["noon_shift_min"] = int(round(((both["min"] + both["max"]) / 2 - (both["min_cs"] + both["max_cs"]) / 2).median())) if len(both) else None
    out["flag"] = bool(out["dark_run"] >= 3 or out["flat_day_h"] >= 24 or out["impossible"] >= 60
                       or (out["noon_shift_min"] is not None and abs(out["noon_shift_min"]) >= 30))
    return out


def other(kind, name):
    df = pd.read_parquet(f"data/{kind}/{name}.parquet")
    col = "power_w" if "power_w" in df.columns else "power_uw"
    s = df.set_index("time")[col]
    s = s[~s.index.duplicated()].sort_index()
    s = s.reindex(pd.date_range(s.index[0].floor("min"), s.index[-1].floor("min"), freq="1min"))
    v = s.to_numpy(dtype=float)
    ok = np.isfinite(v)
    out = {"trace": f"{kind} {name}", "days": round(len(v) / 1440, 1), "missing": 1 - ok.mean(), "negative": float((ok & (v < 0)).mean())}
    same = np.zeros_like(ok)
    p99 = np.nanpercentile(v[ok], 99) if ok.any() else 0.0
    same[1:] = ok[1:] & ok[:-1] & (v[1:] == v[:-1]) & (v[1:] > 0.01 * p99)
    r = runs(same)
    out["flat_h"] = float(r[r + 1 >= 360].sum() / 60) if len(r) else 0.0
    zero = ~ok | (v <= 0)
    rz = runs(zero)
    out["zero_run_d"] = round(float(rz.max()) / 1440, 2) if len(rz) else 0.0
    p = np.nanpercentile(v[ok], 99.9) if ok.any() else np.nan
    spk = ok & (v > 10 * p) if p > 0 else np.zeros_like(ok)
    out["spike"] = int(spk.sum())
    tot = np.nansum(np.clip(v, 0, None))
    out["spike_energy"] = float(np.clip(v[spk], 0, None).sum() / tot) if tot > 0 else 0.0
    out["flag"] = bool(out["flat_h"] >= 24 or out["spike_energy"] >= 0.01)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print("# Trace quality control (post hoc, revision 1)\n")
    print("Generated by `python -I -W ignore src/eval/trace_qc.py`. Checks and thresholds are defined in the script header.\n")
    print("## Outdoor irradiance (station-years used in exploration or confirmation)\n")
    rows = []
    for site in STATIONS:
        for y in YEARS.get(site, range(2020, 2024)):
            if os.path.exists(f"data/midc/{site}_{y}.parquet"):
                rows.append(outdoor(site, y))
    t = pd.DataFrame(rows)
    t["missing"] = (100 * t["missing"]).round(2)
    print(t.to_markdown(index=False, floatfmt=".1f"))
    print("\nmissing in percent of minutes; flat_day_h in hours; dark_run in days.\n")
    print("## Indoor and thermal power\n")
    rows = [other("indoor", f[:-8]) for f in sorted(os.listdir("data/indoor"))]
    rows += [other("thermal", f[:-8]) for f in sorted(os.listdir("data/thermal"))]
    t = pd.DataFrame(rows)
    t["missing"] = (100 * t["missing"]).round(2)
    t["negative"] = (100 * t["negative"]).round(2)
    t["spike_energy"] = (100 * t["spike_energy"]).round(2)
    print(t.to_markdown(index=False, floatfmt=".2f"))
    print("\nmissing and negative in percent of minutes; flat_h in hours; zero_run_d in days.")


if __name__ == "__main__":
    main()
