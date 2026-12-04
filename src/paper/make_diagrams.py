"""TikZ diagrams for the Paper 6 manuscript: study design, PRISMA 2020 flow, node and evaluation model, and
evaluation timeline. The PRISMA counts are computed from the review data, so the diagram updates when the
stream 3 and 4 screening is entered. Writes draft/figs/diag_*.tex, compiles each with pdflatex, and renders
a 300-dpi PNG for the Word copy.
Usage (from Paper6): python -I src/paper/make_diagrams.py
"""
import collections
import csv
import json
import os
import subprocess

import pymupdf

FIG = "draft/figs"
PRE = r"""\documentclass[tikz,border=2pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{libertine}
\usepackage[libertine]{newtxmath}
\usetikzlibrary{positioning,arrows.meta,fit,backgrounds,calc}
\definecolor{cA}{HTML}{2a78d6}\definecolor{cB}{HTML}{eb6834}\definecolor{cC}{HTML}{1baf7a}
\definecolor{cG}{HTML}{6250d6}\definecolor{ink}{HTML}{0b0b0b}\definecolor{ink2}{HTML}{52514e}
\definecolor{tA}{HTML}{e9f1fc}\definecolor{tB}{HTML}{fdeee7}\definecolor{tC}{HTML}{e6f6ef}\definecolor{tG}{HTML}{eeecfb}
\definecolor{tN}{HTML}{f4f3f0}\definecolor{rule}{HTML}{8a8984}
\tikzset{
  box/.style={draw=rule, rounded corners=2pt, fill=white, align=center, inner sep=4pt, font=\footnotesize, text=ink},
  arr/.style={-{Stealth[length=5pt]}, draw=ink2, line width=0.6pt},
  lab/.style={font=\scriptsize, text=ink2, align=center},
  hdr/.style={font=\footnotesize\bfseries, text=ink},
}
\begin{document}\hyphenpenalty=10000 \exhyphenpenalty=10000
"""


def fmt(n):
    return f"{n:,}"


def counts():
    corpus = list(csv.DictReader(open("papers/corpus.csv", encoding="utf-8")))
    rel = [r for r in corpus if r["relevant"] == "1"]
    scr = list(csv.DictReader(open("papers/screen/screening_final.csv", encoding="utf-8")))
    inc = [r for r in scr if r["decision (include/exclude)"].strip().lower() == "include"]
    exc = collections.Counter(r["exclusion code (E1-E5)"].strip() for r in scr if r["decision (include/exclude)"].strip().lower() == "exclude")
    raw = {f: sum(1 for _ in open(f"papers/search/{f}.jsonl", encoding="utf-8")) for f in
           ("citing_anchor", "surveys", "topics", "eval_angle", "eval_angle2")}
    s3 = list(csv.DictReader(open("papers/recall/stream34_records.csv", encoding="utf-8")))
    sheet = list(csv.DictReader(open("papers/screen/screening_final_s3.csv", encoding="utf-8")))
    s3dec = collections.Counter(r["decision (include/exclude)"].strip().lower() for r in sheet)
    s3exc = collections.Counter(r["exclusion code (E1-E5)"].strip() for r in sheet if r["decision (include/exclude)"].strip().lower() == "exclude")
    audit = list(csv.DictReader(open("papers/audit/audit_final.csv", encoding="utf-8")))
    coded = sum(1 for r in audit if r.get("A1 harvest model", "").strip())
    return dict(corpus=len(corpus), rel=len(rel), screened=len(scr), inc=len(inc), exc=exc, raw=raw,
                fulltext=sum(1 for r in scr if r["full_text"] == "yes"), s3=s3, s3sheet=len(sheet), s3dec=s3dec, s3exc=s3exc,
                audit=len(audit), coded=coded)


def prisma():
    c = counts()
    q_hits = sum(v for k, v in c["raw"].items() if k != "citing_anchor")
    total_raw = q_hits + c["raw"]["citing_anchor"]
    dup = total_raw - c["corpus"]
    names = {"E1": "device or materials only", "E2": "grid, building, or vehicle scale", "E3": "harvesting only in passing",
             "E4": "duplicate or superseded", "E5": "not a research contribution", "X-I1": "off-topic",
             "X-I3": "not in English or not peer reviewed", "X-ANCHOR": "the 2018 review itself", "X-I2": "no qualifying contribution"}
    exl = r"\\".join(f"{names.get(k, k)}: {v}" for k, v in sorted(c["exc"].items(), key=lambda kv: -kv[1]) if k)
    s3 = c["s3"]
    s3_new = c["s3sheet"]
    s3_scr_earlier = sum(1 for r in s3 if r["status"].startswith("screened earlier"))
    s3_fail = sum(1 for r in s3 if "failed automated" in r["status"])
    done = sum(c["s3dec"][k] for k in ("include", "exclude"))
    if done < s3_new:
        s3_line = f"Awaiting screening\\\\(n = {fmt(s3_new - done)})"
        inc_line = f"Studies included in the review\\\\(n = {fmt(c['inc'])}; streams 3 and 4 pending)"
    else:
        ex3 = r"\\".join(f"{names.get(k, k)}: {v}" for k, v in sorted(c["s3exc"].items(), key=lambda kv: -kv[1]) if k)
        s3_line = f"Excluded (n = {fmt(c['s3dec']['exclude'])}):\\\\{ex3}"
        inc_line = (f"Studies included in the review (n = {fmt(c['inc'] + c['s3dec']['include'])}: {fmt(c['inc'])} from streams 1 and 2, "
                    f"{fmt(c['s3dec']['include'])} from streams 3 and 4)")
    body = rf"""\begin{{tikzpicture}}[node distance=5mm and 6mm, box/.append style={{text width=46mm}}]
\node[box, fill=tA] (db) {{Records from OpenAlex, 58 structured\\queries, 2018 onward (n = {fmt(q_hits)})}};
\node[box, fill=tA, right=of db] (cit) {{Records from citation searching:\\works citing the 2018 review (n = {fmt(c['raw']['citing_anchor'])})}};
\node[box, fill=tA, right=14mm of cit] (s3) {{Streams 3 and 4: boolean OpenAlex query ({fmt(11085)} records); 60 most-cited per year (n = 540) and a random sample (n = 150)}};
\node[box, below=of $(db)!0.5!(cit)$, text width=60mm] (dedup) {{Records after deduplication (n = {fmt(c['corpus'])})}};
\node[box, fill=tN, right=of dedup, text width=30mm] (dupx) {{Duplicates removed (n = {fmt(dup)})}};
\node[box, below=of dedup, text width=60mm] (auto) {{Records passing the automated title and abstract\\screen (n = {fmt(c['rel'])})}};
\node[box, fill=tN, left=of auto, text width=44mm, xshift=-2mm] (autox) {{Excluded by the automated screen (n = {fmt(c['corpus'] - c['rel'])})}};
\node[box, below=of auto, text width=60mm] (scr) {{Records screened by the authors (n = {fmt(c['screened'])};\\{fmt(c['fulltext'])} in full text, {fmt(c['screened'] - c['fulltext'])} on title and abstract)}};
\node[box, fill=tN, below=3mm of autox, text width=44mm, align=left] (scrx) {{Excluded (n = {fmt(sum(c['exc'].values()))}):\\{exl}}};
\node[box, below=16mm of s3, text width=50mm] (s3d) {{New records screened by the authors after deduplication and the automated screen (n ={fmt(s3_new)}; {s3_scr_earlier} were screened earlier, {s3_fail} failed the automated screen)}};
\node[box, fill=tN, below=of s3d, text width=50mm, align=left] (s3x) {{{s3_line}}};
\node[box, fill=tC, below=12mm of scr, text width=60mm] (inc) {{{inc_line}}};
\node[box, fill=tB, below=of inc, text width=60mm] (frame) {{Audit frame: method papers on prediction, power management, MAC, routing, cross-layer design, and learning-based control (n = 238)}};
\node[box, fill=tB, below=of frame, text width=60mm] (aud) {{Stratified random audit sample (n = 100);\\coded (n = {c['coded']}), awaiting full text (n = {c['audit'] - c['coded']})}};
\draw[arr] (db.south) |- ($(dedup.north)+(0,2mm)$) -- (dedup.north);
\draw[arr] (cit.south) |- ($(dedup.north)+(0,2mm)$) -- (dedup.north);
\draw[arr] (dedup) -- (dupx);
\draw[arr] (dedup) -- (auto);
\draw[arr] (auto) -- (autox);
\draw[arr] (auto) -- (scr);
\draw[arr] (scr.west) -- (scr.west -| scrx.east);
\draw[arr] (scr) -- (inc);
\draw[arr] (s3) -- (s3d);
\draw[arr] (s3d) -- (s3x);
\draw[arr] (s3d.west) -| ($(inc.east)+(10mm,0)$) -- (inc.east);\draw[arr] (inc) -- (frame);
\draw[arr] (frame) -- (aud);
\begin{{scope}}[on background layer]
\foreach \y/\t/\a/\b in {{0/Identification/db/s3, 1/Screening/autox/scrx, 2/Included/inc/aud}} {{}}
\end{{scope}}
\node[hdr, rotate=90, anchor=south] at ($(autox.west |- db.center)+(-4mm,-4mm)$) {{Identification}};
\node[hdr, rotate=90, anchor=south] at ($(autox.west |- scr.north)+(-4mm,6mm)$) {{Screening}};
\node[hdr, rotate=90, anchor=south] at ($(autox.west |- frame.center)+(-4mm,0)$) {{Included}};
\end{{tikzpicture}}
"""
    return body


def design():
    return r"""\begin{tikzpicture}[node distance=4mm and 5mm, box/.append style={text width=30mm, minimum height=13mm}]
% Part I
\node[hdr, text=cA] (p1) {Part I: systematic follow-up review};
\node[box, fill=tA, below=3mm of p1.south west, anchor=north west] (id) {Identification\\four OpenAlex streams:\\citations, 58 queries,\\influence, random};
\node[box, fill=tA, right=of id] (sc) {Screening\\dual, blind 15\%\\sample, recorded\\adjudication};
\node[box, fill=tA, right=of sc] (cd) {Coding\\section, agenda\\item, contribution};
\node[box, fill=tA, below=of id] (q1) {RQ1\\systematic map\\(1,027 papers)};
\node[box, fill=tA, right=of q1] (q2) {RQ2\\scorecard of the\\2018 agenda};
\node[box, fill=tA, right=of q2] (q3) {RQ3\\evidence audit\\(100 sampled\\papers, 10 fields)};
\draw[arr] (id) -- (sc); \draw[arr] (sc) -- (cd);
\draw[arr] (cd.south) -- ++(0,-2mm) -| (q1.north);
\draw[arr] (cd.south) -- ++(0,-2mm) -| (q2.north);
\draw[arr] (cd) -- (q3);
% Part II
\node[hdr, text=cC, anchor=west] (p2) at ($(cd.east |- p1)+(14mm,0)$) {Part II: independent re-evaluation};
\node[box, fill=tC, below=3mm of p2.south west, anchor=north west] (im) {Implementation\\8 predictors, 6 managers\\from their papers;\\every reading};
\node[box, fill=tC, right=of im] (ex) {Exploration\\Golden, Las Vegas\\2015--2020};
\node[box, fill=tG, right=of ex] (fr) {Freeze\\H1--H16 and code\\checksums};
\node[box, fill=tC, below=of im] (bd) {Clairvoyant LP\\bound per\\configuration};
\node[box, fill=tC, right=of bd] (cf) {Confirmation\\16 sealed traces,\\each run once};
\node[box, fill=tG, right=of cf] (vd) {Verdicts\\registered, then\\labelled post hoc};
\draw[arr] (im) -- (ex); \draw[arr] (ex) -- (fr);
\draw[arr] (fr.south) -- ++(0,-2mm) -| (cf.north);
\draw[arr] (bd) -- (cf); \draw[arr] (cf) -- (vd);
\draw[arr] (im) -- (bd);
% synthesis
\node[box, fill=tB, below=9mm of q2, text width=70mm, minimum height=9mm] (syn) {Synthesis: implications, reporting checklist, agenda for the next decade};
\coordinate (mid) at ($(q3.east)!0.5!(bd.west)$);
\draw[arr] (q2.south) -- (syn.north -| q2.south);
\draw[arr] (q3.south) |- (syn.east);
\draw[arr] (vd.south) |- ([yshift=-2mm]syn.east);
\draw[arr, dashed] (q3.east) -- node[lab, above, text width=16mm] {audit fields\\define the\\setting} (bd.west);
\begin{scope}[on background layer]
\node[fit=(p1)(id)(cd)(q1)(q3), draw=cA!50, rounded corners=3pt, inner sep=3pt] {};
\node[fit=(p2)(im)(fr)(bd)(vd), draw=cC!60, rounded corners=3pt, inner sep=3pt] {};
\end{scope}
\end{tikzpicture}
"""


def node_model():
    return r"""\begin{tikzpicture}[node distance=5mm and 9mm, box/.append style={text width=26mm, minimum height=12mm}]
\node[box, fill=tA] (tr) {Harvest trace\\$E_h(t)$: outdoor,\\indoor, thermal};
\node[box, fill=tN, right=of tr] (cv) {Conversion\\efficiency $\eta = 0.8$};
\node[box, fill=tB, right=of cv, text width=30mm] (st) {Storage\\capacity $B$ (2--72 h;\\100 Wh), leakage $\lambda$\\(0 or 1\% per hour)};
\node[box, fill=tN, right=of st] (ld) {Load\\duty cycle $d(t)$;\\downtime if the\\store is empty};
\node[box, fill=tC, below=10mm of cv] (pr) {Predictor\\EWMA, WCMA,\\Pro-Energy, learning};
\node[box, fill=tC, right=of pr, text width=30mm] (mg) {Power manager\\Kansal, LQ-Tracker,\\RLMan, reactive,\\LT-ENO, FHC};
\node[box, fill=tG, above=7mm of cv, text width=30mm] (lp) {Clairvoyant LP bound\\(free, service-\\guaranteed, max-min)};
\node[box, fill=tN, right=of ld, text width=24mm] (me) {Metrics\\throughput / bound,\\downtime, worst day,\\waste};
\draw[arr] (tr) -- (cv); \draw[arr] (cv) -- node[lab, above] {surplus} (st); \draw[arr] (st) -- (ld);
\draw[arr] (tr.south) |- node[lab, pos=0.75, below] {past harvest} (pr.west);
\draw[arr] (pr) -- node[lab, above] {forecast} (mg);
\draw[arr] (st.south) -- node[lab, right] {state of charge} (st.south |- mg.north);
\draw[arr] (mg.east) -| node[lab, pos=0.25, below] {duty $d(t)$} (ld.south);
\draw[arr] (tr.north) |- node[lab, pos=0.75, above] {whole trace} (lp.west);
\draw[arr] (lp.east) -| (me.north);
\draw[arr] (ld) -- (me);
\end{tikzpicture}
"""


def timeline():
    rows = [("Golden, Las Vegas (outdoor)", [(2015, 2021, "cA", "exploration (2015--2020)"), (2021, 2024, "cC", "confirmation")]),
            (r"Eugene, Lafayette, Tucson,\\Kailua-Kona (outdoor)", [(2020, 2021, "rule", "calib."), (2021, 2024, "cC", "confirmation")]),
            ("ETH indoor, 6 positions", [(2017.57, 2019.58, "cC", "confirmation")]),
            ("UVA thermal, 4 of 16 usable", [(2021.38, 2021.58, "cC", "")])]
    x0, sx = 2015, 11.0 / 9
    bottom = -len(rows) * 0.8 - 0.1
    lines = [r"\begin{tikzpicture}[font=\footnotesize]"]
    for yr in range(2015, 2025):
        x = (yr - x0) * sx
        lines.append(rf"\draw[rule!40] ({x:.2f},0.3) -- ({x:.2f},{bottom:.2f});")
        if yr < 2024:
            lines.append(rf"\node[lab] at ({x + sx / 2:.2f},0.5) {{{yr}}};")
    for i, (name, bars) in enumerate(rows):
        y = -i * 0.8 - 0.3
        lines.append(rf"\node[anchor=east, align=right, font=\scriptsize, text=ink] at (-0.15,{y:.2f}) {{{name}}};")
        for a, b, col, lab in bars:
            lines.append(rf"\fill[{col}!75, rounded corners=1.5pt] ({(a - x0) * sx:.2f},{y - 0.2:.2f}) rectangle ({(b - x0) * sx:.2f},{y + 0.2:.2f});")
            if lab:
                lines.append(rf"\node[font=\scriptsize, text=white] at ({((a + b) / 2 - x0) * sx:.2f},{y:.2f}) {{{lab}}};")
            else:
                lines.append(rf"\node[font=\scriptsize, text=ink2, anchor=west] at ({(b - x0) * sx + 0.1:.2f},{y:.2f}) {{confirmation (May--July 2021)}};")
    yl = bottom - 0.4
    for x, col, text in ((0.0, "cA", "exploration: hypotheses derived"), (3.7, "rule", "calibration only, no outcome computed"),
                         (8.9, "cC", "confirmation: each trace run once, after the freeze")):
        lines.append(rf"\fill[{col}!75, rounded corners=1pt] ({x:.2f},{yl - 0.1:.2f}) rectangle ({x + 0.35:.2f},{yl + 0.1:.2f});")
        lines.append(rf"\node[lab, anchor=west] at ({x + 0.4:.2f},{yl:.2f}) {{{text}}};")
    lines.append(r"\end{tikzpicture}")
    return "\n".join(lines) + "\n"


def build(name, body):
    path = f"{FIG}/{name}.tex"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(PRE + body + r"\end{document}" + "\n")
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", f"{name}.tex"], cwd=FIG,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        print(r.stdout[-2500:])
        raise SystemExit(f"{name}: pdflatex failed")
    doc = pymupdf.open(f"{FIG}/{name}.pdf")
    doc[0].get_pixmap(dpi=300).save(f"{FIG}/{name}.png")
    for ext in ("aux", "log"):
        if os.path.exists(f"{FIG}/{name}.{ext}"):
            os.remove(f"{FIG}/{name}.{ext}")
    print("wrote", name)


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    want = sys.argv[1:]
    for nm, fn in (("diag_design", design), ("diag_prisma", prisma), ("diag_node", node_model), ("diag_timeline", timeline)):
        if not want or nm in want:
            build(nm, fn())
