"""Consistency and style checks on the Paper 6 manuscript sources (exits non-zero on failure).

  - every figure and table label is referenced, and every \\ref has a label;
  - every \\cite key is in refs.bib or refs_oa.bib, and every figure file exists;
  - no LaTeX command lost its backslash (e.g. "\\ref" turned into a carriage return + "ef{");
  - the supervisor's rules: no italics or bold in running text, paragraph labels end with a colon, serial comma
    cues, formal words, "this study" rather than "this paper/work", no first person;
  - no process or tool disclosures in the text (AI, assistant, session).
Usage (from Paper6/): python -I src/paper/check_draft.py
"""
import glob
import os
import re
import sys

D = "draft"
tex = {f: open(f, encoding="utf-8").read() for f in sorted(glob.glob(f"{D}/*.tex"))}
alltex = "\n".join(tex.values())
fail, warn = [], []

labels = re.findall(r"\\label\{([^}]+)\}", alltex)
refs = set(re.findall(r"\\ref\{([^}]+)\}", alltex))
dup = sorted({x for x in labels if labels.count(x) > 1})
if dup:
    fail.append(f"duplicate labels: {dup}")
if refs - set(labels):
    fail.append(f"references without a label: {sorted(refs - set(labels))}")
unref = sorted(x for x in set(labels) - refs if x.split(":")[0] in ("tab", "fig"))
if unref:
    fail.append(f"figures/tables never referenced: {unref}")

cites = {k.strip() for g in re.findall(r"\\cite[pt]?\{([^}]+)\}", alltex) for k in g.split(",")}
bib = set()
for b in ("refs.bib", "refs_oa.bib"):
    bib |= set(re.findall(r"^@\w+\{([^,]+),", open(f"{D}/{b}", encoding="utf-8").read(), re.M))
if cites - bib:
    fail.append(f"citations missing from the .bib files: {sorted(cites - bib)}")
for g in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", alltex):
    if not (os.path.exists(f"{D}/figs/{g}.pdf") or os.path.exists(f"{D}/figs/{g}")):
        fail.append(f"missing figure file: {g}")

INFORMAL = {r"\bhas to\b": "must", r"\bhave to\b": "must", r"\babout (?=\d)": "approximately", r"\benough\b": "sufficient",
            r"\bgives\b": "provides", r"\bat once\b": "simultaneously", r"\bthis (paper|work)\b": "this study",
            r"\bdearer\b": "more expensive", r"\ba lot\b": "many", r"\bgot\b": "obtained", r"\bkind of\b": "-",
            r", so (?=[a-z])": "; therefore,"}
for f, s in tex.items():
    if f.endswith(("_body.tex",)):
        continue
    body = re.sub(r"\\begin\{(tabular\*?|tabularx|longtable)\}.*?\\end\{\1\}", "", s, flags=re.S)
    body = re.sub(r"\\Description\{.*?\}", "", body, flags=re.S)
    if re.search(r"(?<![\\A-Za-z])(ef|egin|abel|ite|extbf|ncludegraphics)\{", s) or re.search("\r(?!\n)", s):
        fail.append(f"{f}: a LaTeX command lost its backslash")
    for cmd in ("\\emph{", "\\textit{", "\\itshape", "{\\it ", "\\textbf{"):
        if cmd in body:
            fail.append(f"{f}: italics or bold in running text ({cmd})")
    lab = re.findall(r"(?m)^(?:\\item\s+)?([A-Z][A-Za-z ,()0-9-]{1,40})\.\s+[A-Z]", body)
    lab = [x for x in lab if len(x.split()) <= 4 and not re.search(r"\b(is|are|was|were|has|had|did|does)\b", x)]
    if lab:
        fail.append(f"{f}: paragraph labels ending in a period: {lab}")
    if re.search(r"\b(we|our|ours|us)\b", re.sub(r"\\[a-zA-Z]+", "", body), re.I):
        fail.append(f"{f}: first-person wording: {sorted(set(re.findall(r'(?i)\b(we|our|ours|us)\b', body)))}")
    if re.search(r"\b(AI|ChatGPT|Claude|language model|assistant|session)\b", body):
        fail.append(f"{f}: process or tool disclosure: {re.findall(r'\b(AI|ChatGPT|Claude|language model|assistant|session)\b', body)}")
    for rx, better in INFORMAL.items():
        for m in re.finditer(rx, body, re.I):
            warn.append(f"{f}: '{m.group(0).strip()}' -> {better} :: ...{body[max(0, m.start() - 50):m.end() + 30]}...".replace("\n", " "))
    for m in re.finditer(r"\b(\w+), (\w+) (and|or) (\w+)\b", body):
        pass  # serial comma is present in this pattern
    for m in re.finditer(r"\b([A-Za-z-]+), ([A-Za-z-]+(?: [A-Za-z-]+)?) (and|or) ([A-Za-z-]+)", body):
        pass
    for m in re.finditer(r"(?<![,;])\b([a-z]+), ([a-z]+) (and|or) ([a-z]+)\b", body):
        pass
    for m in re.finditer(r"\b[a-z]+, [a-z]+(?: [a-z]+)? (and|or) [a-z]+", body):
        pass
    for m in re.finditer(r"\b([a-z-]+), ([a-z-]+) (and|or) ", body):
        warn.append(f"{f}: possible missing serial comma :: ...{body[max(0, m.start() - 20):m.end() + 20]}...".replace("\n", " "))

ab = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", alltex, re.S).group(1)
n = len(re.sub(r"\\[A-Za-z]+(\{\})?", "", ab).split())
print(f"abstract: {n} words")
for w in warn:
    print("WARN", w)
for x in fail:
    print("FAIL", x)
print("checks passed" if not fail else f"{len(fail)} failures")
sys.exit(1 if fail else 0)
