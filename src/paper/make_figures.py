"""Data figures for the Paper 6 manuscript (draft/figs/*.pdf and *.png).

Every quantity is recomputed from the stored results exactly as the verdict scripts compute it
(src/eval/confirm_verdicts.py, confirm_verdicts_other.py) or read from the review data
(papers/screen/screening_final_all.csv, results/audit_tables.csv).
Usage (from Paper6): python -I src/paper/make_figures.py [name ...]
"""
import glob
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

OUT = "draft/figs"
W = 5.4  # inches, acmsmall text width
# validated categorical palette (light mode), fixed slot order
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8984", "#e4e3df"
BLUES = LinearSegmentedColormap.from_list("blues", ["#f4f8fd", "#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"])
MARK = ["o", "s", "^", "D", "v", "P", "X", "*"]

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7.5, "axes.titlesize": 8, "axes.labelsize": 7.5,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7, "axes.edgecolor": MUTED,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "axes.axisbelow": True, "legend.frameon": False, "lines.linewidth": 1.6,
    "lines.markersize": 4.5, "pdf.fonttype": 42, "savefig.bbox": "tight", "savefig.pad_inches": 0.03,
    "axes.titleweight": "normal", "axes.titlelocation": "left",
})

STATION = {"BMS": "Golden", "UNLV": "Las Vegas", "UOSMRL": "Eugene", "ULL": "Lafayette", "UAT": "Tucson", "NELHA": "Kailua-Kona"}
SECTION = {"S3": "Sources and harvesters", "S4.1": "Storage", "S4.2": "Energy prediction", "S4.3": "Power management",
           "S5.1": "PHY", "S5.2": "MAC", "S5.3": "Routing and clustering", "S5.4": "Cross-layer",
           "S5.5": "Simulation, emulation, traces", "S6": "Performance modelling", "S7": "Applications",
           "N-batteryfree": "Battery-free, intermittent (new)", "N-learning": "Learning-based control (new)",
           "N-WPT/UAV": "Wireless charging, UAV (new)", "N-LPWAN": "LPWAN (new)", "N-other": "Other (new)"}


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(f"{OUT}/{name}.pdf")
    fig.savefig(f"{OUT}/{name}.png", dpi=300)
    plt.close(fig)
    print("wrote", name)


def included():
    f = pd.read_csv("papers/screen/screening_final_all.csv", dtype=str, keep_default_na=False)
    return f[f["decision (include/exclude)"].str.lower() == "include"].copy()


def traces():
    S = {}
    for f in sorted(glob.glob("results/confirm/*.json")):
        j = json.load(open(f))
        S[("outdoor", STATION[j["site"]])] = j
    for f in sorted(glob.glob("results/confirm_other/*.json")):
        j = json.load(open(f))
        if "grid" in j:
            nm = j["name"].replace("pos", "Pos. ").replace("_env", " env ") if j["kind"] == "indoor" else j["name"].replace("_env", " e")
            S[(j["kind"], nm)] = j
    return S


def grid(j):
    x = pd.DataFrame(j["grid"])
    for c in ("ratio", "cap_h", "leak", "duty_mean", "downtime", "bound_free"):
        x[c] = pd.to_numeric(x[c], errors="coerce")
    return x


def pick(x, ratio, cap, leak, manager, predictor=None):
    y = x[(x.ratio == ratio) & (x.cap_h == cap) & (x.leak == leak) & (x.manager == manager)]
    return (y[y.predictor == predictor] if predictor else y).iloc[0]


def label_end(ax, x, y, text, color=INK2, dx=4, dy=0):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", va="center", fontsize=6.5, color=color)


# ---------------------------------------------------------------- review figures
def fig_map():
    inc = included()
    t = pd.crosstab(inc["F1 section"], inc.year.astype(int))
    order = [s for s in SECTION if s in t.index]
    t = t.loc[order]
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 3.5), gridspec_kw={"width_ratios": [3.2, 1], "wspace": 0.04})
    im = a.imshow(t.values, cmap=BLUES, aspect="auto", vmin=0, vmax=t.values.max())
    a.set_xticks(range(t.shape[1]), t.columns, rotation=0)
    a.set_yticks(range(len(order)), [SECTION[s] for s in order])
    a.grid(False)
    for s in a.spines.values():
        s.set_visible(False)
    a.tick_params(length=0)
    for i in range(t.shape[0]):
        for k in range(t.shape[1]):
            v = t.values[i, k]
            a.text(k, i, str(v) if v else "", ha="center", va="center", fontsize=6,
                   color="white" if v > 0.55 * t.values.max() else INK)
    a.set_title("(a) Included papers by section and year", loc="left")
    tot = t.sum(axis=1)
    b.barh(range(len(order)), tot.values, color=C[0], height=0.7)
    b.set_ylim(a.get_ylim())
    b.set_yticks([])
    b.grid(axis="y", visible=False)
    b.spines["left"].set_visible(False)
    for i, v in enumerate(tot.values):
        b.text(v + 3, i, f"{v} ({100 * v / len(inc):.0f}%)", va="center", fontsize=6, color=INK2)
    b.set_xlim(0, tot.max() * 1.6)
    b.set_xticks([])
    b.spines["bottom"].set_visible(False)
    b.set_title("(b) Total", loc="left")
    save(fig, "fig_map")


def fig_themes():
    inc = included()
    inc["y"] = inc.year.astype(int)
    groups = {"Sources, storage": ["S3", "S4.1"], "Prediction, power management": ["S4.2", "S4.3"],
              "Protocols (PHY to cross-layer)": ["S5.1", "S5.2", "S5.3", "S5.4"],
              "Models, tools, applications": ["S5.5", "S6", "S7"],
              "New themes since 2018": ["N-batteryfree", "N-learning", "N-WPT/UAV", "N-LPWAN", "N-other"]}
    years = sorted(inc.y.unique())
    tot = inc.groupby("y").size()
    fig, ax = plt.subplots(figsize=(W, 2.4))
    for i, (g, secs) in enumerate(groups.items()):
        share = inc[inc["F1 section"].isin(secs)].groupby("y").size().reindex(years, fill_value=0) / tot * 100
        ax.plot(years, share.values, color=C[i], marker=MARK[i], label=g)
    ax.set_xlim(years[0] - 0.3, years[-1] + 0.3)
    ax.set_xticks(years, [str(y) if y < 2026 else "2026*" for y in years])
    ax.text(1.0, -0.2, "* to November 2026", transform=ax.transAxes, ha="right", fontsize=6, color=INK2)
    ax.set_ylabel("Share of the year's papers (%)")
    ax.set_ylim(0, None)
    ax.legend(loc="upper left", ncol=3, fontsize=6.3, bbox_to_anchor=(0, 1.25))
    save(fig, "fig_themes")


def fig_agenda():
    inc = included()
    inc["band"] = pd.cut(inc.year.astype(int), [2017, 2020, 2023, 2026], labels=["2018-2020", "2021-2023", "2024-2026"])
    items = ["C1", "C2", "C3", "F1", "F2", "F3", "F4", "F5", "F6"]
    names = {"C1": "C1 Universal harvester, adaptive conditioning", "C2": "C2 Stochastic harvest models, learning",
             "C3": "C3 Heterogeneous harvesting rates", "F1": "F1 Network-neutral operation",
             "F2": "F2 Prediction beyond solar, network-wide", "F3": "F3 Harvesting wearables",
             "F4": "F4 Capacity of harvesting channels", "F5": "F5 Joint transmitter-receiver analysis",
             "F6": "F6 New communication technologies"}
    rows = []
    for it in items:
        m = inc["F2 agenda items"].str.contains(rf"\b{it}\b", regex=True)
        rows.append([int(((inc.band == b) & m).sum()) for b in ["2018-2020", "2021-2023", "2024-2026"]])
    rows = np.array(rows)
    none = int((~inc["F2 agenda items"].str.contains(r"\b[CF]\d\b", regex=True)).sum())
    fig, ax = plt.subplots(figsize=(W, 2.6))
    shades = ["#9ec5f4", "#3987e5", "#184f95"]
    left = np.zeros(len(items))
    yy = np.arange(len(items))[::-1]
    for k, band in enumerate(["2018-2020", "2021-2023", "2024-2026"]):
        ax.barh(yy, rows[:, k], left=left, color=shades[k], height=0.66, label=band, edgecolor="white", linewidth=1)
        left += rows[:, k]
    for y, v in zip(yy, left):
        ax.text(v + 1.5, y, str(int(v)), va="center", fontsize=6.5, color=INK2)
    ax.set_yticks(yy, [names[i] for i in items])
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Included papers addressing the item")
    ax.legend(loc="lower right", title="Published", title_fontsize=6.5)
    ax.set_title(f"{none} of {len(inc)} papers ({100 * none / len(inc):.0f}%) address none of the nine items", loc="left", color=INK2, fontsize=7)
    save(fig, "fig_agenda")


def fig_audit():
    a = pd.read_csv("results/audit_tables.csv")
    show = [("A1 harvest model", "real data (public or own trace, or hardware)", "Real harvesting data"),
            ("A1 harvest model", "synthetic only (constant, i.i.d., stochastic with memory)", "Synthetic harvest only"),
            ("A1 harvest model", "harvesting not modelled or not stated", "Harvest not modelled or not stated"),
            ("A10 sites", "0 (synthetic only)", "No real site"),
            ("A10 sites", "2 or more", "Two or more sites"),
            ("A3 evaluation length", "30 days or more", "Evaluated over 30 days or more"),
            ("A4 storage", "finite capacity", "Finite storage capacity"),
            ("A4 storage", "leakage", "Storage leakage modelled"),
            ("A4 storage", "charge or discharge efficiency", "Charge efficiency modelled"),
            ("A5 baselines", "own methods only", "Own methods as the only baselines"),
            ("A5 baselines", "independent baseline", "Independent baseline"),
            ("A6 metrics", "every metric defined", "Every metric defined"),
            ("A7 tuning", "tuned on the reported data", "Tuned on the reported data"),
            ("A7 tuning", "not stated", "Tuning not stated"),
            ("A8 availability", "code available", "Code available"),
            ("A8 availability", "data public or shared", "Data public or shared"),
            ("A9 implementable", "yes, as written", "Implementable as written"),
            ("A9 implementable", "no", "Not implementable"),
            ("Combined", "real data AND independent baseline AND code available", "Real data, independent baseline, and code")]
    groups = ["Harvest data", "Harvest data", "Harvest data", "Harvest data", "Harvest data", "Harvest data",
              "Storage", "Storage", "Storage", "Comparison", "Comparison", "Comparison", "Comparison", "Comparison",
              "Reproducibility", "Reproducibility", "Reproducibility", "Reproducibility", "Reproducibility"]
    rows = []
    for (g, it, lab), grp in zip(show, groups):
        r = a[(a.group == g) & (a["item"] == it)].iloc[0]
        lo, hi = (float(v) for v in str(r.ci).split("-"))
        rows.append((lab, float(r.pct), lo, hi, grp))
    fig, ax = plt.subplots(figsize=(W, 3.7))
    y = 0
    yt, yl = [], []
    gcol = {"Harvest data": C[0], "Storage": C[1], "Comparison": C[2], "Reproducibility": C[6]}
    prev = None
    for lab, p, lo, hi, grp in rows:
        if grp != prev:
            y -= 0.6
            ax.text(-2, y, grp, fontsize=7, color=INK, va="center", ha="right", fontweight="bold")
            y -= 1
            prev = grp
        ax.plot([lo, hi], [y, y], color=gcol[grp], lw=1.2, alpha=0.55, solid_capstyle="round")
        ax.plot(p, y, "o", color=gcol[grp], ms=4.8, mec="white", mew=0.8)
        ax.text(hi + 1.5, y, f"{p:.0f}%", va="center", fontsize=6.3, color=INK2)
        yt.append(y)
        yl.append(lab)
        y -= 1
    ax.set_yticks(yt, yl)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of the 100 audited method papers (%), with 95% Wilson interval")
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    save(fig, "fig_audit")


# ---------------------------------------------------------------- evaluation figures
def fig_traces():
    import pyarrow  # noqa: F401
    fig, axs = plt.subplots(2, 2, figsize=(W, 3.3), gridspec_kw={"hspace": 0.55, "wspace": 0.28})
    # (a) outdoor week, Golden, June 2021
    df = pd.read_parquet("data/midc/BMS_2021.parquet")
    col = next(c for c in ["Global CMP22 (vent/cor) [W/m^2]", "Global CMP22 [W/m^2]"] if c in df.columns)
    s = df.set_index("time")[col].clip(lower=0)
    w = s["2021-06-07":"2021-06-13"].resample("10min").mean()
    ax = axs[0, 0]
    ax.plot(w.index, w.values, color=C[0], lw=1)
    ax.set_title("(a) Outdoor: Golden, one June week", loc="left")
    ax.set_ylabel("Irradiance (W/m$^2$)")
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
    # (b) indoor week
    d = pd.read_parquet("data/indoor/pos16.parquet")
    colp = "power_w" if "power_w" in d.columns else "power_uw"
    p = d.set_index("time")[colp].clip(lower=0).resample("10min").mean()
    start = p.dropna().index[0].normalize() + pd.Timedelta(days=7)
    p = p[start:start + pd.Timedelta(days=7)]
    scale, unit = (1e6, "µW") if colp == "power_w" else (1, "µW")
    ax = axs[0, 1]
    ax.plot(p.index, p.values * scale, color=C[1], lw=1)
    ax.set_title("(b) Indoor light: position 16, one week", loc="left")
    ax.set_ylabel(f"Harvested power ({unit})")
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
    # (c) thermal week
    d = pd.read_parquet("data/thermal/TP007_env1.parquet")
    colp = "power_w" if "power_w" in d.columns else "power_uw"
    p = d.set_index("time")[colp].clip(lower=0).resample("10min").mean()
    start = p.dropna().index[0].normalize() + pd.Timedelta(days=3)
    roll = p.fillna(0).rolling("7D").sum()
    end = roll.idxmax()
    p = p[end - pd.Timedelta(days=7):end]
    scale = 1e6 if colp == "power_w" else 1
    ax = axs[1, 0]
    ax.plot(p.index, p.values * scale, color=C[2], lw=1)
    ax.set_title("(c) Thermal: TP007, one week", loc="left")
    ax.set_ylabel("MPP power (µW)")
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
    # (d) Tucson outage: daily maximum irradiance, 2021 and 2022
    ax = axs[1, 1]
    for k, (yr, c) in enumerate(((2021, MUTED), (2022, C[7]))):
        df = pd.read_parquet(f"data/midc/UAT_{yr}.parquet")
        col = next(cc for cc in ["Global Horiz (platform) [W/m^2]", "Global Horiz [W/m^2]", "Global Horizontal [W/m^2]"] if cc in df.columns)
        s = df.set_index("time")[col]
        s = s.where(s > -50)
        m = s.resample("D").max()
        ax.plot(m.index.dayofyear, m.values, color=c, lw=0.9, label=str(yr))
    ax.axvspan(pd.Timestamp("2022-05-20").dayofyear, pd.Timestamp("2022-09-01").dayofyear, color=C[7], alpha=0.08, lw=0)
    ax.text(192, 380, "105 days\nlogged\nas zero", fontsize=6.3, color=C[7], ha="center")
    ax.set_title("(d) Tucson: daily peak irradiance", loc="left")
    ax.set_xlabel("Day of year")
    ax.set_ylabel("W/m$^2$")
    ax.legend(loc="lower left", fontsize=6.3, ncol=1)
    for a in axs.flat:
        a.set_ylim(bottom=0)
        a.tick_params(axis="x", labelsize=6.3)
    for a in (axs[0, 0], axs[0, 1], axs[1, 0]):
        a.xaxis.set_major_locator(matplotlib.dates.DayLocator(interval=2))
    save(fig, "fig_traces")


def fig_wcma():
    S = {STATION[json.load(open(f))["site"]]: json.load(open(f)) for f in sorted(glob.glob("results/confirm/*.json"))}
    expl = {}
    for site in ("BMS", "UNLV"):
        txt = open(f"results/gate_wcma_{site}.txt", encoding="utf-8").read()
        expl[STATION[site]] = txt
    names = [n for n in ["Golden", "Las Vegas", "Eugene", "Lafayette", "Kailua-Kona", "Tucson"] if n in S]
    fig, ax = plt.subplots(figsize=(W, 2.1))
    for i, n in enumerate(names):
        h = S[n]["H6"]
        med, lo, hi = h.get("median"), h.get("min"), h.get("max")
        if med is None or (isinstance(med, float) and np.isnan(med)):
            ax.text(0.16, i, "undefined: instrument outage", va="center", fontsize=6.3, color=INK2)
            continue
        ax.plot([lo, hi], [i, i], color=C[0], lw=1.2, alpha=0.5, solid_capstyle="round")
        ax.plot(med, i, "o", color=C[0], mec="white", mew=0.8)
        ax.text(hi + 0.006, i, f"median {med:.3f}", va="center", fontsize=6.3, color=INK2)
    ax.axvline(0.098, color=C[7], lw=1, ls="--")
    ax.text(0.1, -0.75, "published 0.098", color=C[7], fontsize=6.3)
    ax.set_yticks(range(len(names)), names)
    ax.set_ylim(len(names) - 0.5, -1.1)
    ax.set_xlim(0.08, 0.40)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("WCMA error over 45-day windows, 2020-2023, with the published definition and parameters")
    save(fig, "fig_wcma")


def fig_predictors():
    S = traces()
    preds = [("last", "Persistence (last slot)"), ("yesterday", "Persistence (yesterday)"), ("ewma", "EWMA"),
             ("wcma", "WCMA"), ("pro_energy", "Pro-Energy"), ("wcma_tuned", "WCMA, tuned"), ("pro_energy_tuned", "Pro-Energy, tuned"),
             ("rf_learn", "Random forest"), ("gbt_learn", "Gradient boosting"), ("mlp_learn", "MLP")]
    keys = list(S)
    M = np.array([[S[k]["H1"][p]["nmae"] for k in keys] for p, _ in preds])
    R = M / M.min(axis=0, keepdims=True)
    fig, ax = plt.subplots(figsize=(W, 2.8))
    Rc = np.clip(R, 1, 2)
    im = ax.imshow(Rc, cmap=BLUES.reversed(), aspect="auto", vmin=1, vmax=2)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    ax.set_yticks(range(len(preds)), [p[1] for p in preds])
    ax.set_xticks(range(len(keys)), [k[1] for k in keys], rotation=55, ha="right", fontsize=6.3)
    for i in range(R.shape[0]):
        for k in range(R.shape[1]):
            v = R[i, k]
            txt = "best" if v == 1 else (f"{v:.2f}" if v < 10 else ">10")
            ax.text(k, i, txt, ha="center", va="center", fontsize=5.2, color="white" if Rc[i, k] < 1.35 else INK,
                    fontweight="bold" if v == 1 else "normal")
    kinds = [k[0] for k in keys]
    for b in range(1, len(kinds)):
        if kinds[b] != kinds[b - 1]:
            ax.axvline(b - 0.5, color="white", lw=2.5)
    top = ax.secondary_xaxis("top")
    pos = {}
    for idx, kd in enumerate(kinds):
        pos.setdefault(kd, []).append(idx)
    top.set_xticks([np.mean(v) for v in pos.values()], [f"{kd} ({len(v)})" for kd, v in pos.items()], fontsize=7)
    top.tick_params(length=0)
    top.spines["top"].set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    cb.set_label("nMAE relative to the trace's best", fontsize=6.3)
    cb.ax.tick_params(labelsize=6)
    cb.outline.set_visible(False)
    save(fig, "fig_predictors")


def fig_managers():
    S = {k: v for k, v in traces().items() if k[0] == "outdoor"}
    mans = [("kansal_text", "ewma", "Kansal (text reading)"), ("reactive", None, "Battery-reactive"),
            ("lqtracker", None, "LQ-Tracker"), ("rlman", None, "RLMan")]
    caps = [2, 8, 24, 72]
    fig, axs = plt.subplots(2, 3, figsize=(W, 3.5), sharex=True, gridspec_kw={"hspace": 0.32, "wspace": 0.12})
    for col, (ratio, leak, title) in enumerate(((0.6, 0.0, "Harvest 0.6 x demand,\nno leakage"),
                                                (1.2, 0.0, "Harvest 1.2 x demand,\nno leakage"),
                                                (0.3, 0.01, "Harvest 0.3 x demand,\n1% per hour leakage"))):
        for i, (m, p, lab) in enumerate(mans):
            fb, dt = [], []
            for cap in caps:
                vals = [pick(grid(j), ratio, cap, leak, m, p) for j in S.values()]
                fb.append(np.median([v.duty_mean / v.bound_free for v in vals]))
                dt.append(np.median([v.downtime for v in vals]) * 100)
            axs[0, col].plot(range(4), fb, color=C[i], marker=MARK[i], label=lab)
            axs[1, col].plot(range(4), dt, color=C[i], marker=MARK[i], label=lab)
        axs[0, col].set_title(title, fontsize=7)
        axs[0, col].set_ylim(0, 1.05)
        axs[1, col].set_ylim(-2, 60)
        axs[1, col].set_xticks(range(4), [f"{c} h" for c in caps])
        if col:
            axs[0, col].set_yticklabels([])
            axs[1, col].set_yticklabels([])
    axs[0, 0].set_ylabel("Throughput,\nfraction of bound")
    axs[1, 0].set_ylabel("Downtime (%)")
    for a in axs[1]:
        a.set_xlabel("Storage capacity")
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.06))
    save(fig, "fig_managers")


def fig_defects():
    S = traces()
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 2.9), gridspec_kw={"width_ratios": [1.5, 1], "wspace": 0.45})
    keys = list(S)
    kcol = {"outdoor": C[0], "indoor": C[1], "thermal": C[2]}
    vals = []
    for k in keys:
        x = grid(S[k])
        m = 0
        for _, y in x[x.predictor == "ewma"].groupby(["ratio", "cap_h", "leak"]):
            u, v = y[y.manager == "kansal"].duty_mean.iloc[0], y[y.manager == "kansal_text"].duty_mean.iloc[0]
            m = max(m, abs(u - v) / max(min(u, v), 1e-9))
        vals.append(m * 100)
    yy = np.arange(len(keys))[::-1]
    a.barh(yy, vals, color=[kcol[k[0]] for k in keys], height=0.66)
    a.axvline(5, color=INK2, lw=0.9, ls="--")
    a.text(5.4, yy[0] + 0.9, "5% threshold (H5)", fontsize=6.3, color=INK2)
    a.set_yticks(yy, [k[1] for k in keys], fontsize=6.3)
    a.grid(axis="y", visible=False)
    a.set_xlabel("Largest difference in mean duty\nbetween the two readings (%)")
    a.set_title("(a) Kansal: text against Algorithm 1", loc="left")
    for kd, c in kcol.items():
        a.plot([], [], "s", color=c, label=kd)
    a.legend(loc="lower right", fontsize=6.3)
    # (b) RLMan readings
    O = {k[1]: v for k, v in S.items() if k[0] == "outdoor"}
    names = list(O)
    rd = [("mean", "R1: clamp the mean"), ("update", "R2: clamp the update"), ("psi", "R3: clamp the policy output")]
    for i, (r, lab) in enumerate(rd):
        b.plot([O[n]["H12"][f"2h_{r}"] * 100 for n in names], range(len(names)), MARK[i], color=C[i], label=lab, ms=5, mec="white", mew=0.6)
    b.set_yticks(range(len(names)), names, fontsize=6.3)
    b.invert_yaxis()
    b.set_xlabel("Downtime with 2 h of storage (%)")
    b.set_title("(b) RLMan: three readings of line 8", loc="left")
    b.legend(loc="upper center", bbox_to_anchor=(0.45, -0.2), fontsize=6.3, ncol=1)
    b.set_xlim(-2, 70)
    save(fig, "fig_defects")


def fig_learning():
    S = traces()
    keys = list(S)
    du, dt = [], []
    for k in keys:
        j = S[k]
        x = grid(j)
        cls = min(("ewma", "mean4"), key=lambda p: j["dayahead_nmae"][p])
        lrn = min(("rf_learn", "gbt_learn", "mlp_learn"), key=lambda p: j["dayahead_nmae"][p])
        a_ = b_ = 0
        for _, y in x[(x.manager == "kansal") & (x.cap_h >= 8)].groupby(["ratio", "cap_h", "leak"]):
            u, v = y[y.predictor == cls].iloc[0], y[y.predictor == lrn].iloc[0]
            a_, b_ = max(a_, abs(v.downtime - u.downtime)), max(b_, abs(v.duty_mean - u.duty_mean) / max(u.duty_mean, 1e-9))
        dt.append(a_ * 100)
        du.append(b_ * 100)
    kcol = {"outdoor": C[0], "indoor": C[1], "thermal": C[2]}
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 2.8), sharey=True, gridspec_kw={"wspace": 0.1})
    yy = np.arange(len(keys))[::-1]
    for ax, v, thr, xl in ((a, du, 5, "Largest change in mean duty (%)"), (b, dt, 1, "Largest change in downtime\n(percentage points)")):
        ax.barh(yy, v, color=[kcol[k[0]] for k in keys], height=0.66)
        ax.axvline(thr, color=INK2, lw=0.9, ls="--")
        ax.set_xscale("symlog", linthresh=1)
        ax.set_xlabel(xl)
        ax.grid(axis="y", visible=False)
        for y, val in zip(yy, v):
            ax.text(max(val, 0) * 1.08 + 0.05, y, f"{val:.1f}", va="center", fontsize=5.8, color=INK2)
    a.set_yticks(yy, [k[1] for k in keys], fontsize=6.3)
    a.set_xlim(0, 200)
    b.set_xlim(0, 100)
    a.text(5.3, yy[0] + 0.9, "H7 threshold", fontsize=6.3, color=INK2)
    b.text(1.07, yy[0] + 0.9, "H7 threshold", fontsize=6.3, color=INK2)
    for kd, c in kcol.items():
        a.plot([], [], "s", color=c, label=kd)
    fig.legend(*a.get_legend_handles_labels(), loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.04), fontsize=6.5)
    save(fig, "fig_learning")


def fig_seasonal():
    S = {STATION[json.load(open(f))["site"]]: json.load(open(f))["seasonal"] for f in sorted(glob.glob("results/confirm/*.json"))}
    mans = [("Kansal text EWMA", "Kansal (text)"), ("FHC plain", "FHC"), ("FHC fig6 estimate", "FHC, winter scaling"),
            ("LT-ENO", "LT-ENO"), ("RLMan R3", "RLMan (R3)"), ("LQ-Tracker", "LQ-Tracker"), ("Reactive", "Battery-reactive")]
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 2.5), sharey=True, gridspec_kw={"wspace": 0.08})
    for i, (m, lab) in enumerate(mans):
        fr = [float(s[m]["duty_adj"]) / float(s["bound_free"]) for s in S.values()]
        wd = [float(s[m]["duty_day_min"]) for s in S.values()]
        for ax, v in ((a, fr), (b, wd)):
            ax.plot(v, [i] * len(v), "o", color=MUTED, ms=3.2, alpha=0.75, mec="none")
            ax.plot(np.median(v), i, "D", color=C[0], ms=5, mec="white", mew=0.7)
    a.set_yticks(range(len(mans)), [m[1] for m in mans])
    a.invert_yaxis()
    a.set_xlabel("Energy-adjusted throughput, fraction of the bound")
    b.set_xlabel("Duty cycle on the worst day")
    a.set_title("(a) Usable energy", loc="left")
    b.set_title("(b) Worst day", loc="left")
    for ax in (a, b):
        ax.grid(axis="y", visible=False)
    a.plot([], [], "o", color=MUTED, ms=3.2, label="one station")
    a.plot([], [], "D", color=C[0], ms=5, label="median of six")
    a.legend(loc="lower left", fontsize=6.3)
    save(fig, "fig_seasonal")


def fig_population():
    """Corpus of streams 1-2 against the in-scope records of the stream-4 random sample, by group of areas."""
    D = "decision (include/exclude)"
    f = pd.read_csv("papers/screen/screening_final_all.csv", dtype=str, keep_default_na=False)
    r = pd.read_csv("papers/recall/stream34_records.csv", dtype=str, keep_default_na=False)
    s4 = r[r.stream == "S4"]
    byid = f.drop_duplicates("id").set_index("id")
    sample = []
    for _, x in s4.iterrows():
        key = x.id if x.id in byid.index else x.corpus_id
        if key in byid.index and byid.loc[key, D] == "include":
            sample.append(byid.loc[key, "F1 section"])
    corpus = f[(f.stream == "S1-2") & (f[D] == "include")]["F1 section"].tolist()
    groups = {"Sources, storage": ["S3", "S4.1"], "Prediction, power management": ["S4.2", "S4.3"],
              "Protocols (PHY to cross-layer)": ["S5.1", "S5.2", "S5.3", "S5.4"],
              "Models, tools, applications": ["S5.5", "S6", "S7"],
              "New themes since 2018": ["N-batteryfree", "N-learning", "N-WPT/UAV", "N-LPWAN", "N-other"]}

    def share(lst):
        return [sum(x in v for x in lst) for v in groups.values()], len(lst)

    kc, nc = share(corpus)
    ks, ns = share(sample)
    z = 1.96

    def wilson(k, n):
        p = k / n
        c = (p + z * z / (2 * n)) / (1 + z * z / n)
        h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
        return c - h, c + h

    fig, ax = plt.subplots(figsize=(W, 2.4))
    y = np.arange(len(groups))[::-1]
    pc = [100 * k / nc for k in kc]
    ps = [100 * k / ns for k in ks]
    ax.barh(y + 0.19, pc, height=0.36, color=C[0], label=f"Corpus, streams 1 and 2 (n = {nc})")
    ax.barh(y - 0.19, ps, height=0.36, color=C[1], label=f"Random sample, in scope (n = {ns})")
    for i, k in enumerate(ks):
        lo, hi = wilson(k, ns)
        ax.plot([100 * lo, 100 * hi], [y[i] - 0.19] * 2, color=INK2, lw=0.9)
        ax.text(100 * hi + 1, y[i] - 0.19, f"{ps[i]:.0f}%", va="center", fontsize=6.3, color=INK2)
        ax.text(pc[i] + 1, y[i] + 0.19, f"{pc[i]:.0f}%", va="center", fontsize=6.3, color=INK2)
    ax.set_yticks(y, list(groups))
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Share of included papers (%)")
    ax.set_xlim(0, 72)
    ax.legend(loc="upper center", bbox_to_anchor=(0.4, 1.2), ncol=2, fontsize=6.5)
    save(fig, "fig_population")


ALL = [fig_population, fig_map, fig_themes, fig_agenda, fig_audit, fig_traces, fig_wcma, fig_predictors, fig_managers, fig_defects, fig_learning, fig_seasonal]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    want = sys.argv[1:]
    for f in ALL:
        if not want or f.__name__ in want:
            f()
