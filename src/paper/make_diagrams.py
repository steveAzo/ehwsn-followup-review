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
import re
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


PRE_PRISMA = r"""\documentclass[tikz,border=1pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{tgheros}
\renewcommand{\familydefault}{\sfdefault}
\usetikzlibrary{arrows.meta,calc}
% Colours and line work of the official PRISMA 2020 flow-diagram template (Page et al., BMJ 2021;372:n71, CC BY 4.0).
\definecolor{phdr}{HTML}{FFC000}\definecolor{phdrl}{HTML}{BF9000}
\definecolor{pbar}{HTML}{9DC3E6}\definecolor{pbarl}{HTML}{41719C}
\tikzset{
  pbox/.style={draw=black, line width=0.5pt, fill=white, align=left, inner xsep=3.5pt, inner ysep=3pt, anchor=north west,
               font=\fontsize{6.4}{7.6}\selectfont},
  paud/.style={pbox, dash pattern=on 2pt off 1.2pt},
  parr/.style={-{Triangle[length=3.6pt, width=3pt]}, line width=0.5pt, draw=black},
  phead/.style={draw=phdrl, fill=phdr, rounded corners=2.5pt, line width=0.5pt, align=center, font=\fontsize{6.8}{8.2}\selectfont\bfseries},
  pside/.style={draw=pbarl, fill=pbar, rounded corners=2.5pt, line width=0.5pt},
}
\makeatletter
\newdimen\prow
% \prowbelow{a,b,c}: set \prow to the lowest south anchor of the listed nodes.
\newcommand\prowbelow[1]{\global\prow=\maxdimen\foreach \n in {#1}{\pgfextracty{\pgf@ya}{\pgfpointanchor{\n}{south}}%
  \ifdim\pgf@ya<\prow\global\prow=\pgf@ya\fi}}
\makeatother
\newcommand\nn[1]{\mbox{(n\,=\,#1)}}
\newcommand\sub[1]{\par\noindent\hangindent=1.3em\hspace*{0.6em}#1\par}
\newcommand\subsub[1]{\par\noindent\hangindent=1.9em\hspace*{1.2em}#1\par}
\begin{document}\hyphenpenalty=10000 \exhyphenpenalty=10000 \sloppy
"""

REASONS = {"E1": "Device or materials only", "E2": "Grid, building, or vehicle scale", "E3": "Harvesting only in passing",
           "E4": "Duplicate or superseded", "E5": "Not a research contribution", "X-I1": "Off-topic",
           "X-I2": "No qualifying contribution", "X-I3": "Not in English or not peer reviewed", "X-ANCHOR": "The 2018 review itself"}


def prisma_counts():
    """Every number in the PRISMA flow, from the screening data, with the balance checks the diagram relies on."""
    dk, ek = "decision (include/exclude)", "exclusion code (E1-E5)"
    raw = {f: [json.loads(x)["id"] for x in open(f"papers/search/{f}.jsonl", encoding="utf-8")] for f in
           ("citing_anchor", "surveys", "topics", "eval_angle", "eval_angle2")}
    corpus = list(csv.DictReader(open("papers/corpus.csv", encoding="utf-8")))
    scr = list(csv.DictReader(open("papers/screen/screening_final.csv", encoding="utf-8")))
    k = dict(q_raw=sum(len(v) for f, v in raw.items() if f != "citing_anchor"), cit_raw=len(raw["citing_anchor"]),
             unique=len(corpus), auto_out=sum(1 for r in corpus if r["relevant"] != "1"), screened=len(scr))
    k["dup"] = k["q_raw"] + k["cit_raw"] - k["unique"]
    ta = [r for r in scr if r["full_text"] != "yes"]
    ft = [r for r in scr if r["full_text"] == "yes"]
    k["ta_ex"] = collections.Counter(r[ek].strip() for r in ta if r[dk].strip() == "exclude")
    k["ft_ex"] = collections.Counter(r[ek].strip() for r in ft if r[dk].strip() == "exclude")
    k["ta_in"] = sum(1 for r in ta if r[dk].strip() == "include")
    k["ft_n"], k["ft_in"] = len(ft), sum(1 for r in ft if r[dk].strip() == "include")
    k["inc12"] = k["ta_in"] + k["ft_in"]
    assert k["unique"] - k["auto_out"] == k["screened"]
    assert k["screened"] - sum(k["ta_ex"].values()) - k["ta_in"] == k["ft_n"]
    assert k["ft_n"] - sum(k["ft_ex"].values()) == k["ft_in"]
    # Streams 3 and 4: one row per stream draw; a work drawn by both streams has two rows.
    s34 = list(csv.DictReader(open("papers/recall/stream34_records.csv", encoding="utf-8")))
    sheet = list(csv.DictReader(open("papers/screen/screening_final_s3.csv", encoding="utf-8")))
    ids12 = {r["id"] for r in corpus}
    first = {}
    for r in s34:
        first.setdefault(r["id"], r)
    k["s3_raw"] = sum(1 for r in s34 if r["stream"] == "S3")
    k["s4_raw"] = sum(1 for r in s34 if r["stream"] == "S4")
    k["s34_dup_within"] = len(s34) - len(first)
    k["s34_dup_12"] = sum(1 for i in first if i in ids12)
    k["s34_auto_out"] = sum(1 for i, r in first.items() if i not in ids12 and r["status"] == "failed automated screen")
    k["s34_screened"] = len(sheet)
    k["s34_ex"] = collections.Counter(r[ek].strip() for r in sheet if r[dk].strip() == "exclude")
    k["s34_in"] = sum(1 for r in sheet if r[dk].strip() == "include")
    assert len(first) - k["s34_dup_12"] - k["s34_auto_out"] == k["s34_screened"]
    assert k["s34_screened"] - sum(k["s34_ex"].values()) == k["s34_in"]
    audit = list(csv.DictReader(open("papers/audit/audit_final.csv", encoding="utf-8")))
    k["audit"] = len(audit)
    k["coded"] = sum(1 for r in audit if r.get("A1 harvest model", "").strip())
    return k


def prisma():
    k = prisma_counts()

    def reasons(cnt):
        return "".join(rf"\sub{{{REASONS[c]} (n = {fmt(v)})}}" for c, v in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0])))

    # Column left edges and widths (cm): stage bar, then main and side boxes of each identification column.
    xa, xas, xb, xbs, wm, ws = 0.62, 3.22, 7.37, 9.97, 2.30, 3.85
    gap = 0.42
    body = rf"""\begin{{tikzpicture}}[x=1cm, y=1cm]
% Column headers
\node[phead, anchor=north west, text width={xas + ws - xa - 0.2:.2f}cm, minimum height=0.62cm] (h1) at ({xa:.2f},0)
  {{Identification of studies via databases and citation searching (streams 1 and 2)}};
\node[phead, anchor=north west, text width={xbs + ws - xb - 0.2:.2f}cm, minimum height=0.62cm] (h2) at ({xb:.2f},0)
  {{Identification of studies via a database search added by protocol amendment (streams 3 and 4)}};
% Identification
\prowbelow{{h1,h2}}
\node[pbox, text width={wm - 0.25:.2f}cm, minimum height=1.85cm] (a1) at ({xa:.2f},\prow-0.32cm)
  {{Records identified from\textsuperscript{{*}}:\sub{{OpenAlex queries (n = {fmt(k['q_raw'])})}}\sub{{Citation searching (n = {fmt(k['cit_raw'])})}}}};
\node[pbox, text width={ws - 0.25:.2f}cm, minimum height=1.85cm] (a1s) at ({xas:.2f},\prow-0.32cm)
  {{Records removed before screening:\sub{{Duplicate records removed (n = {fmt(k['dup'])})}}\sub{{Records marked as ineligible by automation tools (n = {fmt(k['auto_out'])})\textsuperscript{{**}}}}}};
\node[pbox, text width={wm - 0.25:.2f}cm, minimum height=1.85cm] (b1) at ({xb:.2f},\prow-0.32cm)
  {{Records identified from\textsuperscript{{*}}:\sub{{OpenAlex boolean query:}}\subsub{{stream 3 (n = {fmt(k['s3_raw'])})}}\subsub{{stream 4 (n = {fmt(k['s4_raw'])})}}}};
\node[pbox, text width={ws - 0.25:.2f}cm, minimum height=1.85cm] (b1s) at ({xbs:.2f},\prow-0.32cm)
  {{Records removed before screening:\sub{{Duplicate records removed (n = {fmt(k['s34_dup_within'] + k['s34_dup_12'])}):}}\subsub{{drawn by both streams (n = {k['s34_dup_within']})}}\subsub{{already in streams 1 and 2 (n = {k['s34_dup_12']})}}\sub{{Records marked as ineligible by automation tools (n = {k['s34_auto_out']})\textsuperscript{{**}}}}}};
% Screening
\prowbelow{{a1,a1s,b1,b1s}}
\node[pbox, text width={wm - 0.25:.2f}cm] (a2) at ({xa:.2f},\prow-{gap}cm) {{Records screened\\(n = {fmt(k['screened'])})}};
\node[pbox, text width={ws - 0.25:.2f}cm] (a2s) at ({xas:.2f},\prow-{gap}cm)
  {{Records excluded on title and abstract, no full text obtained (n = {sum(k['ta_ex'].values())}):{reasons(k['ta_ex'])}}};
\node[pbox, text width={wm - 0.25:.2f}cm] (b2) at ({xb:.2f},\prow-{gap}cm) {{Records screened\\(n = {fmt(k['s34_screened'])})}};
\node[pbox, text width={ws - 0.25:.2f}cm] (b2s) at ({xbs:.2f},\prow-{gap}cm)
  {{Records excluded on title and abstract (n = {sum(k['s34_ex'].values())}):{reasons(k['s34_ex'])}}};
\prowbelow{{a2,a2s}}
\node[pbox, text width={wm - 0.25:.2f}cm] (a3) at ({xa:.2f},\prow-{gap}cm) {{Reports sought for retrieval\\(n = {fmt(k['screened'] - sum(k['ta_ex'].values()))})}};
\node[pbox, text width={ws - 0.25:.2f}cm] (a3s) at ({xas:.2f},\prow-{gap}cm)
  {{Reports not retrieved (n = {k['ta_in']}): eligibility decided on title and abstract, all included\textsuperscript{{\dag}}}};
\prowbelow{{a3,a3s}}
\node[pbox, text width={wm - 0.25:.2f}cm] (a4) at ({xa:.2f},\prow-{gap}cm) {{Reports assessed for eligibility (n = {k['ft_n']})}};
\node[pbox, text width={ws - 0.25:.2f}cm] (a4s) at ({xas:.2f},\prow-{gap}cm)
  {{Reports excluded (n = {sum(k['ft_ex'].values())}):{reasons(k['ft_ex'])}}};
% Included
\prowbelow{{a4,a4s,b2s}}
\node[pbox, text width={wm - 0.25:.2f}cm] (a5) at ({xa:.2f},\prow-{gap + 0.05}cm)
  {{Studies included (n = {k['inc12']}):\sub{{on full text ({k['ft_in']})}}\sub{{on title and abstract ({k['ta_in']})}}}};
\node[pbox, text width={wm - 0.25:.2f}cm] (b5) at ({xb:.2f},\prow-{gap + 0.05}cm)
  {{Studies included (n = {k['s34_in']}):\sub{{on title and abstract ({k['s34_in']})}}}};
\prowbelow{{a5,b5}}
\node[pbox, text width={wm - 0.25:.2f}cm, line width=0.9pt] (tot) at ({xa:.2f},\prow-{gap}cm)
  {{Studies included in review (n = {fmt(k['inc12'] + k['s34_in'])})\\Reports of included studies (n = {fmt(k['inc12'] + k['s34_in'])})}};
\prowbelow{{tot}}
\node[paud, text width={xas + ws - xa - 0.25:.2f}cm] (frm) at ({xa:.2f},\prow-{gap}cm)
  {{Evidence audit frame: included method papers of streams 1 and 2 on prediction, power management, MAC, routing, cross-layer design, and learning-based control (n = 238)}};
\node[paud, text width={xbs + ws - xb - 0.25:.2f}cm, minimum height=0cm] (aud) at ({xb:.2f},\prow-{gap}cm)
  {{Stratified random audit sample (n = {k['audit']}), all coded from the full text (n = {k['coded']})}};
% Stage bars
\foreach \t/\top/\bot in {{Identification/a1/a1, Screening/a2/a4s, Included/a5/frm}} {{
  \path let \p1 = (\top.north), \p2 = (\bot.south) in
    node[pside, anchor=north west, minimum width=0.42cm, minimum height=\y1-\y2] (bar\t) at (0,\y1) {{}};
  \node[rotate=90, font=\fontsize{{6.8}}{{8.2}}\selectfont\bfseries] at (bar\t.center) {{\t}};
}}
% Arrows
\foreach \m/\s in {{a1/a1s, b1/b1s, a2/a2s, b2/b2s, a3/a3s, a4/a4s}} {{\draw[parr] (\m.east) -- (\m.east -| \s.west);}}
\foreach \u/\v in {{a1/a2, a2/a3, a3/a4, a4/a5, a5/tot, b1/b2, b2/b5}} {{\draw[parr] (\u.south) -- (\v.north);}}
\draw[parr] (b5.south) |- (tot.east);
\draw[parr] (tot.south) -- (tot.south |- frm.north);
\draw[parr] (frm.east |- aud.west) -- (aud.west);
\end{{tikzpicture}}
"""
    return re.sub(r"\(n = ([0-9,]+)\)", lambda m: r"\nn{" + m.group(1) + "}", body)

def design():
    """Study design, drawn at the text width of the article so that its type prints at true size."""
    lane, gapx, wbox, hbox, pitch = 6.55, 0.80, 6.55, 1.02, 1.32
    xb = lane + gapx
    wrq = (wbox - 2 * 0.22) / 3

    def y(r):
        return -0.36 - r * pitch

    rows_a = [("Identification", "Four OpenAlex streams: citation search, 58 structured queries, most-cited works, and a random sample"),
              ("Screening", "All records by one author; a blind 15\\% sample by the other; a reason recorded for every decision"),
              ("Coding", "Section of the 2018 taxonomy, agenda items addressed, and contribution type")]
    rows_b = [("Implementation", "Eight predictors and six power managers from their original papers; every reading of an ambiguity"),
              ("Exploration", "Two outdoor stations, 2015--2020; hypotheses derived"),
              ("Freeze", "Hypotheses H1--H16 and checksums of the confirmation code fixed"),
              ("Confirmation", "16 sealed outdoor, indoor, and thermal traces, each run once, scored against a clairvoyant bound"),
              ("Verdicts", "Registered verdicts; analyses after the freeze labelled post hoc")]
    out = [r"""\begin{tikzpicture}[x=1cm, y=1cm,
  sbox/.style={draw=black, line width=0.5pt, fill=white, align=left, inner xsep=4pt, inner ysep=3pt, anchor=north west,
               font=\fontsize{7.2}{8.6}\selectfont, minimum height=%.2fcm},
  ttl/.style={font=\fontsize{8}{9.6}\selectfont\bfseries, anchor=south west, inner sep=0pt}]""" % hbox]
    out.append(rf"\node[ttl] at (0,0) {{Part I: systematic follow-up review}};")
    out.append(rf"\node[ttl] at ({xb:.2f},0) {{Part II: independent re-evaluation}};")
    out.append(rf"\draw[line width=0.8pt] (0,-0.12) -- ({lane:.2f},-0.12); \draw[line width=0.8pt] ({xb:.2f},-0.12) -- ({xb + lane:.2f},-0.12);")
    for i, (t, d) in enumerate(rows_a):
        out.append(rf"\node[sbox, text width={wbox - 0.28:.2f}cm] (a{i}) at (0,{y(i):.2f}) {{\textbf{{{t}}}\\{d}}};")
    rq = [("RQ1", "Systematic map of 1,027 papers"), ("RQ2", "Scorecard of the 2018 agenda"), ("RQ3", "Evidence audit of 100 sampled papers")]
    for j, (t, d) in enumerate(rq):
        out.append(rf"\node[sbox, text width={wrq - 0.28:.2f}cm] (q{j}) at ({j * (wrq + 0.22):.2f},{y(3):.2f}) {{\textbf{{{t}}}\\{d}}};")
    for i, (t, d) in enumerate(rows_b):
        out.append(rf"\node[sbox, text width={wbox - 0.28:.2f}cm] (b{i}) at ({xb:.2f},{y(i):.2f}) {{\textbf{{{t}}}\\{d}}};")
    ys = y(5) - 0.05
    out.append(rf"\node[sbox, text width={xb + lane - 0.28:.2f}cm, minimum height=0.62cm, align=center] (syn) at (0,{ys:.2f})"
               r" {\textbf{Synthesis}: implications, reporting checklist, and an agenda for the next decade};")
    out.append(r"\foreach \u/\v in {a0/a1, a1/a2, b0/b1, b1/b2, b2/b3, b3/b4} {\draw[parr] (\u.south) -- (\v.north);}")
    out.append(r"\coordinate (split) at ($(a2.south)+(0,-0.15)$);")
    out.append(r"\draw[line width=0.5pt] (a2.south) -- (split);")
    out.append(r"\foreach \q in {q0, q1, q2} {\draw[parr] (split) -| (\q.north);}")
    out.append(r"\foreach \q in {q0, q1, q2} {\draw[parr] (\q.south) -- (\q.south |- syn.north);}")
    out.append(r"\draw[parr] (b4.south) -- (b4.south |- syn.north);")
    out.append(r"\draw[parr, dash pattern=on 2.4pt off 1.6pt] (q2.east |- b3.west) -- (b3.west);")
    out.append(r"\end{tikzpicture}")
    return "\n".join(out) + "\n"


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
        fh.write((PRE_PRISMA if name in ("diag_prisma", "diag_design") else PRE) + body + r"\end{document}" + "\n")
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", f"{name}.tex"], cwd=FIG,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        print(r.stdout[-2500:])
        raise SystemExit(f"{name}: pdflatex failed")
    doc = pymupdf.open(f"{FIG}/{name}.pdf")
    doc[0].get_pixmap(dpi=600 if name in ("diag_prisma", "diag_design") else 300).save(f"{FIG}/{name}.png")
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
