"""Download the curated reading list for Paper 6 scoping.

Reads papers/curated.txt, one entry per line, "<group>|<key>|<selector>", where selector is
  doi:<doi>, arxiv:<id>, url:<direct pdf url>, or title:<substring of a title in search/*.jsonl>.
For each entry it tries the known OA PDF, every OpenAlex location, Unpaywall, Europe PMC, and arXiv.
A download counts only if the file starts with %PDF. Resumable: entries already on disk are skipped.
Writes papers/fetch_log.tsv and papers/MANUAL_DOWNLOAD.md (what the user must fetch by hand).
Usage (from Paper6/papers): python -I ../src/lit/fetch_curated.py
"""
import glob
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

UA = {"User-Agent": "Paper6-litreview/0.1"}
MAIL = "research-scoping@users.noreply.org"


def get(url, timeout=45):
    for attempt in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:
                time.sleep(8 * (attempt + 1))
                continue
            raise


def norm(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def try_pdf(url, path):
    try:
        data = get(url, 60)
    except Exception:  # noqa: BLE001
        return False
    if data and data[:5] == b"%PDF-":
        with open(path, "wb") as fh:
            fh.write(data)
        return True
    return False


def load_hits():
    hits = {}
    for f in glob.glob("search/*.jsonl"):
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            if r.get("title"):
                hits.setdefault(norm(r["title"]), r)
    return hits


def oa_record(doi):
    url = f"https://api.openalex.org/works/https://doi.org/{urllib.parse.quote(doi)}?mailto={MAIL}"
    return json.loads(get(url))


def candidates(doi, known, title):
    seen = []
    if known:
        seen.append(known)
    if doi:
        if doi.lower().startswith("10.48550/arxiv."):
            seen.append("https://arxiv.org/pdf/" + doi.split("arxiv.", 1)[-1])
        try:
            w = oa_record(doi)
            for loc in w.get("locations") or []:
                for k in ("pdf_url", "landing_page_url"):
                    if loc.get(k):
                        seen.append(loc[k])
        except Exception:  # noqa: BLE001
            pass
        try:
            u = json.loads(get(f"https://api.unpaywall.org/v2/{urllib.parse.quote(doi)}?email={MAIL}"))
            for loc in u.get("oa_locations") or []:
                for k in ("url_for_pdf", "url"):
                    if loc.get(k):
                        seen.append(loc[k])
        except Exception:  # noqa: BLE001
            pass
        try:
            q = json.loads(get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
                {"query": f'DOI:"{doi}"', "format": "json"})))
            for res in q.get("resultList", {}).get("result", []):
                if res.get("pmcid"):
                    seen.append(f"https://europepmc.org/articles/{res['pmcid']}?pdf=render")
        except Exception:  # noqa: BLE001
            pass
    if title:
        try:
            words = " AND ".join(f'ti:"{w}"' for w in re.findall(r"[A-Za-z]{5,}", title)[:6])
            root = ET.fromstring(get("https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
                {"search_query": words, "max_results": 5})))
            ns = {"a": "http://www.w3.org/2005/Atom"}
            for e in root.findall("a:entry", ns):
                if norm(e.find("a:title", ns).text)[:60] == norm(title)[:60]:
                    seen.append("https://arxiv.org/pdf/" + e.find("a:id", ns).text.rsplit("/abs/", 1)[-1])
            time.sleep(3)
        except Exception:  # noqa: BLE001
            pass
    out = []
    for u in seen:
        if u not in out:
            out.append(u)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    hits = load_hits()
    os.makedirs("pdf", exist_ok=True)
    log, missing = [], []
    for line in open("curated.txt", encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        group, key, sel = line.split("|", 2)
        kind, val = sel.split(":", 1)
        path = f"pdf/{group}_{key}.pdf"
        doi, known, title = None, None, None
        if kind == "doi":
            doi = val
        elif kind == "arxiv":
            known = f"https://arxiv.org/pdf/{val}"
        elif kind == "url":
            known = val
        elif kind == "title":
            n = norm(val)
            match = [r for k, r in hits.items() if n in k]
            if not match:
                print("NOHIT", key, val, flush=True)
                missing.append((group, key, val, ""))
                continue
            r = sorted(match, key=lambda x: -(x.get("cites") or 0))[0]
            doi = (r.get("doi") or "").replace("https://doi.org/", "") or None
            known, title = r.get("pdf"), r["title"]
        if os.path.exists(path) and open(path, "rb").read(5) == b"%PDF-":
            log.append((key, "have", ""))
            continue
        ok = None
        for u in candidates(doi, known, title):
            if try_pdf(u, path):
                ok = u
                break
        print(("OK  " if ok else "MISS"), group, key, (ok or doi or title or "")[:90], flush=True)
        log.append((key, "ok" if ok else "miss", ok or ""))
        if not ok:
            missing.append((group, key, title or val, f"https://doi.org/{doi}" if doi else ""))
        time.sleep(0.5)
    with open("fetch_log.tsv", "w", encoding="utf-8") as fh:
        for row in log:
            fh.write("\t".join(row) + "\n")
    with open("MANUAL_DOWNLOAD.md", "w", encoding="utf-8") as fh:
        fh.write("# Papers to download manually (Paper 6)\n\nSave each PDF into `Paper6/papers/pdf/` under exactly the file name shown.\n\n")
        fh.write("| Save as | Title | Link |\n|---|---|---|\n")
        for g, k, t, u in missing:
            fh.write(f"| {g}_{k}.pdf | {t} | {u} |\n")
    print(f"\nDone. Missing {len(missing)}.")


if __name__ == "__main__":
    main()
