"""Second download pass for relevant records that fetch_corpus.py missed. Open-access routes only:

  1. PubMed Central open-access data on AWS (pmc-oa-opendata bucket), when Europe PMC lists a PMCID;
  2. Semantic Scholar Graph API openAccessPdf link;
  3. every OpenAlex location with a pdf_url (institutional repositories, preprint servers).
A file counts only if it starts with %PDF. Rewrites the record's line in fetch_log.tsv as ok2.
Usage (from Paper6/papers): python -I ../src/lit/retry_corpus.py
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
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_corpus import fname, get, try_pdf  # noqa: E402

S2 = threading.Lock()  # Semantic Scholar without a key: about one request per second
LOG = threading.Lock()


def pmc_pdf(doi):
    try:
        q = json.loads(get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
            {"query": f'DOI:"{doi}"', "format": "json", "resultType": "lite"}), 30))
        pmcids = [x["pmcid"] for x in q.get("resultList", {}).get("result", []) if x.get("pmcid")]
    except Exception:  # noqa: BLE001
        return []
    out = []
    for pmc in pmcids[:1]:
        try:
            xml = get("https://pmc-oa-opendata.s3.amazonaws.com/?" + urllib.parse.urlencode(
                {"list-type": 2, "prefix": pmc + ".", "max-keys": 50}), 30).decode("utf-8", "replace")
            out += ["https://pmc-oa-opendata.s3.amazonaws.com/" + k for k in re.findall(r"<Key>([^<]+\.pdf)</Key>", xml)]
        except Exception:  # noqa: BLE001
            pass
    return sorted(out, reverse=True)  # latest version first


def s2_pdf(doi):
    with S2:
        time.sleep(1.1)
        try:
            r = json.loads(get(f"https://api.semanticscholar.org/graph/v1/paper/DOI:{urllib.parse.quote(doi)}?fields=openAccessPdf", 30))
            u = (r.get("openAccessPdf") or {}).get("url")
            return [u] if u else []
        except Exception:  # noqa: BLE001
            return []


def oa_locations(wid):
    try:
        w = json.loads(get(f"https://api.openalex.org/works/{wid}?select=locations", 30))
        return [loc["pdf_url"] for loc in w.get("locations") or [] if loc.get("pdf_url")]
    except Exception:  # noqa: BLE001
        return []


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = {r["id"]: r for r in csv.DictReader(open("corpus.csv", encoding="utf-8")) if r["relevant"] == "1"}
    lines = [ln.rstrip("\n").split("\t") for ln in open("fetch_log.tsv", encoding="utf-8")]
    todo = [p[0] for p in lines if p[1] == "miss" and p[0] in rows]
    got = {}

    def work(wid):
        r = rows[wid]
        path = "pdf/" + fname(r)
        tried, ok = {r["oa_pdf"]}, None
        for stage in (lambda: pmc_pdf(r["doi"]) if r["doi"] else [], lambda: s2_pdf(r["doi"]) if r["doi"] else [],
                      lambda: oa_locations(wid)):
            for u in stage():
                if u in tried or "mdpi.com" in u:
                    continue
                tried.add(u)
                if try_pdf(u, path):
                    ok = u
                    break
            if ok:
                break
        with LOG:
            if ok:
                got[wid] = (ok, os.path.basename(path))
            print(f"{'OK  ' if ok else 'MISS'} {r['year']} {(r['title'] or '')[:80]}", flush=True)

    with ThreadPoolExecutor(6) as ex:
        list(ex.map(work, todo))
    with open("fetch_log.tsv", "w", encoding="utf-8") as fh:
        for p in lines:
            if p[0] in got:
                p = [p[0], "ok", got[p[0]][0], got[p[0]][1]]
            fh.write("\t".join(p) + "\n")
    print(f"\nRetry done: recovered {len(got)} of {len(todo)}")


if __name__ == "__main__":
    main()
