"""Download open-access PDFs for every relevant record in papers/corpus.csv.

Sources, in order, all open access: the OpenAlex best-OA PDF link, every Unpaywall OA location,
the Europe PMC render of a PMC copy, and an arXiv paper whose title matches. No publisher paywall
pages are requested. A file counts only if it starts with %PDF and is under 40 MB.
Resumable: files already on disk are skipped. Writes papers/fetch_log.tsv (id, status, url, file).
File name: <year>_<FirstAuthorSurname>_<first title words>_<OpenAlex id>.pdf
Usage (from Paper6/papers): python -I ../src/lit/fetch_corpus.py
"""
import csv
import json
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "Paper6-litreview/0.1"}
MAIL = "research-scoping@users.noreply.org"
MAXB = 40 * 1024 * 1024
ARX = threading.Lock()  # arXiv asks for one request every 3 s
LOG = threading.Lock()


def get(url, timeout=60):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read(MAXB + 1)


def norm(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def fname(r):
    sur = re.sub(r"[^A-Za-z]", "", (r["authors"].split(";")[0].strip().split(" ") or ["X"])[-1]) or "X"
    words = "_".join(re.findall(r"[A-Za-z0-9]+", r["title"] or "")[:6])
    return f"{r['year']}_{sur}_{words}_{r['id']}.pdf"


def try_pdf(url, path):
    try:
        data = get(url, 90)
    except Exception:  # noqa: BLE001
        return False
    if data[:5] == b"%PDF-" and len(data) <= MAXB:
        with open(path, "wb") as fh:
            fh.write(data)
        return True
    return False


def candidates(r):
    out = [r["oa_pdf"]] if r["oa_pdf"] else []
    doi = r["doi"]
    if doi:
        try:
            u = json.loads(get(f"https://api.unpaywall.org/v2/{urllib.parse.quote(doi)}?email={MAIL}", 30))
            for loc in u.get("oa_locations") or []:
                if loc.get("url_for_pdf"):
                    out.append(loc["url_for_pdf"])
        except Exception:  # noqa: BLE001
            pass
        try:
            q = json.loads(get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
                {"query": f'DOI:"{doi}"', "format": "json"}), 30))
            for res in q.get("resultList", {}).get("result", []):
                if res.get("pmcid"):
                    out.append(f"https://europepmc.org/articles/{res['pmcid']}?pdf=render")
        except Exception:  # noqa: BLE001
            pass
    return list(dict.fromkeys(out))


def arxiv(title):
    with ARX:
        return _arxiv(title)


def _arxiv(title):
    try:
        words = " AND ".join(f'ti:"{w}"' for w in re.findall(r"[A-Za-z]{5,}", title)[:6])
        root = ET.fromstring(get("https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
            {"search_query": words, "max_results": 5}), 30))
        time.sleep(3)
        ns = {"a": "http://www.w3.org/2005/Atom"}
        for e in root.findall("a:entry", ns):
            if norm(e.find("a:title", ns).text)[:60] == norm(title)[:60]:
                return "https://arxiv.org/pdf/" + e.find("a:id", ns).text.rsplit("/abs/", 1)[-1]
    except Exception:  # noqa: BLE001
        time.sleep(3)
    return None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = [r for r in csv.DictReader(open("corpus.csv", encoding="utf-8")) if r["relevant"] == "1"]
    os.makedirs("pdf", exist_ok=True)
    done = {}
    if os.path.exists("fetch_log.tsv"):
        for line in open("fetch_log.tsv", encoding="utf-8"):
            p = line.rstrip("\n").split("\t")
            done[p[0]] = p
    log = open("fetch_log.tsv", "a", encoding="utf-8")
    todo = [r for r in rows if not os.path.exists("pdf/" + fname(r)) and done.get(r["id"], [None, None])[1] not in ("ok", "miss")]
    stats = {"ok": 0, "miss": 0}

    def work(r):
        path = "pdf/" + fname(r)
        ok = None
        for u in candidates(r):
            if try_pdf(u, path):
                ok = u
                break
        if not ok and r["title"]:
            u = arxiv(r["title"])
            if u and try_pdf(u, path):
                ok = u
        with LOG:
            stats["ok" if ok else "miss"] += 1
            log.write("\t".join([r["id"], "ok" if ok else "miss", ok or "", os.path.basename(path) if ok else ""]) + "\n")
            log.flush()
            print(f"{sum(stats.values())}/{len(todo)} {'OK  ' if ok else 'MISS'} {r['year']} {(r['title'] or '')[:80]}", flush=True)

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(work, todo))
    print(f"\nDone. ok {stats['ok']}, miss {stats['miss']}")


if __name__ == "__main__":
    main()
