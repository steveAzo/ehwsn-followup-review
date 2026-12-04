"""BibTeX for cited corpus papers, built from OpenAlex metadata (no publisher scraping).

Inputs: draft/cite_ids.txt (one OpenAlex work id or DOI per line; '#' comments allowed), plus every paper in the
audit sample (papers/audit/audit_final.csv) and the 40 most-cited included reviews.
Outputs: draft/refs_oa.bib and draft/oa_keys.csv (id, doi, key, first author, year, title, venue). Works whose DOI is
already in draft/refs.bib keep that entry's key.
Usage (from Paper6): python -I src/paper/oa_bib.py
"""
import csv
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

UA = {"User-Agent": "Paper6-litreview/0.1"}
MAILTO = "research-scoping@users.noreply.org"
SPECIAL = {"&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_"}


def ascii_name(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z]", "", s)


def tex(s):
    s = s or ""
    s = re.sub(r"<[^>]+>", "", s)  # OpenAlex titles can carry <i>, <sub> tags
    s = s.replace("‐", "-").replace("‑", "-").replace("–", "--").replace("—", "---")
    s = s.replace("‘", "`").replace("’", "'").replace("“", "``").replace("”", "''")
    out = []
    for ch in s:
        if ord(ch) > 255:  # outside what T1/Latin-1 sets directly: transliterate (e.g. Vietnamese, Greek letters)
            base = unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode()
            ch = base if base else {"μ": "$\\mu$", "α": "$\\alpha$", "β": "$\\beta$", "−": "-"}.get(ch, "")
        out.append(SPECIAL.get(ch, ch))
    return "".join(out)


def protect(title):
    # keep acronyms and capitalised technical words in sentence-case styles
    return re.sub(r"\b([A-Za-z]*[A-Z][A-Za-z0-9]*[A-Z0-9][A-Za-z0-9]*)\b", r"{\1}", title)


def fetch(ids, dois):
    out = []
    sel = "id,doi,title,publication_year,authorships,primary_location,biblio,type"
    for chunk, field in [(ids[i:i + 50], "openalex_id") for i in range(0, len(ids), 50)] + \
                        [(dois[i:i + 50], "doi") for i in range(0, len(dois), 50)]:
        if not chunk:
            continue
        url = "https://api.openalex.org/works?" + urllib.parse.urlencode(
            {"filter": f"{field}:" + "|".join(chunk), "per-page": 50, "select": sel, "mailto": MAILTO})
        for attempt in range(4):
            try:
                out += json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90))["results"]
                break
            except Exception as e:  # noqa: BLE001
                if attempt == 3:
                    raise
                print("retry", e)
                time.sleep(10 * (attempt + 1))
        time.sleep(1)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    want = []
    for line in open("draft/cite_ids.txt", encoding="utf-8"):
        line = line.split("#")[0].strip()
        if line:
            want.append(line)
    audit = [r["id"] for r in csv.DictReader(open("papers/audit/audit_final.csv", encoding="utf-8"))]
    scr = list(csv.DictReader(open("papers/screen/screening_final_all.csv", encoding="utf-8")))
    corpus = {r["id"]: r for r in csv.DictReader(open("papers/corpus_all.csv", encoding="utf-8"))}
    reviews = [r["id"] for r in scr if r["decision (include/exclude)"] == "include" and r["F3 contribution type"] == "survey"]
    reviews.sort(key=lambda i: -int(corpus[i]["cites"] or 0))
    want += audit + reviews[:40]
    ids = sorted({w for w in want if re.fullmatch(r"W\d+", w)})
    dois = sorted({w.lower() for w in want if w.startswith("10.")})
    works = fetch(ids, dois)
    existing = open("draft/refs.bib", encoding="utf-8").read()
    have = {d.lower(): k for k, d in re.findall(r"@\w+\{(\w+),.*?DOI=\{([^}]+)\}", existing, flags=re.S)}
    taken = set(re.findall(r"@\w+\{(\w+),", existing))
    # keep the keys of works already keyed (hand-written \cite commands depend on them)
    import os
    prev = {}
    if os.path.exists("draft/oa_keys.csv"):
        prev = {r["id"]: r["key"] for r in csv.DictReader(open("draft/oa_keys.csv", encoding="utf-8"))}
    taken |= set(prev.values())
    rows, entries = [], []
    for w in sorted(works, key=lambda w: (w["publication_year"] or 0, w["id"])):
        doi = (w.get("doi") or "").replace("https://doi.org/", "").lower()
        auths = [a["author"]["display_name"] for a in w.get("authorships", []) if a.get("author")]
        # some OpenAlex records lump several authors into one comma-separated name; split them
        auths = [p.strip() for a in auths for p in a.split(",") if p.strip()]
        first = auths[0] if auths else "Anonymous"
        if doi and doi in have:
            key = have[doi]
        else:
            wid = w["id"].rsplit("/", 1)[-1]
            if wid in prev:
                key = prev[wid]
            else:
                base = (ascii_name(first.split()[-1]) or "Anon") + str(w["publication_year"])
                key, k = base, 0
                while key in taken:
                    k += 1
                    key = base + "abcdefghijklmnopqrstuvwxyz"[k - 1]
                taken.add(key)
            src = (w.get("primary_location") or {}).get("source") or {}
            venue = src.get("display_name") or ""
            b = w.get("biblio") or {}
            typ = w.get("type") or "article"
            is_conf = src.get("type") == "conference" or "proceedings" in venue.lower() or "conference" in venue.lower() \
                or "symposium" in venue.lower() or "workshop" in venue.lower()
            kind = "inproceedings" if is_conf else ("incollection" if typ == "book-chapter" else "article")
            vfield = "booktitle" if kind != "article" else "journal"
            names = " and ".join(tex(a) for a in auths[:12]) + (" and others" if len(auths) > 12 else "")
            f = [f"  author = {{{names}}}", f"  title = {{{protect(tex(w.get('title')))}}}",
                 f"  {vfield} = {{{tex(venue)}}}", f"  year = {{{w['publication_year']}}}"]
            if b.get("volume"):
                f.append(f"  volume = {{{tex(b['volume'])}}}")
            if b.get("issue"):
                f.append(f"  number = {{{tex(b['issue'])}}}")
            if b.get("first_page"):
                pages = b["first_page"] + (f"--{b['last_page']}" if b.get("last_page") and b["last_page"] != b["first_page"] else "")
                f.append(f"  pages = {{{tex(pages)}}}")
            if doi:
                f.append(f"  doi = {{{doi}}}")
            entries.append(f"@{kind}{{{key},\n" + ",\n".join(f) + "\n}\n")
        rows.append({"id": w["id"].rsplit("/", 1)[-1], "doi": doi, "key": key, "first_author": first,
                     "year": w["publication_year"], "title": w.get("title"),
                     "venue": ((w.get("primary_location") or {}).get("source") or {}).get("display_name")})
    open("draft/refs_oa.bib", "w", encoding="utf-8").write("\n".join(entries))
    with open("draft/oa_keys.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    missing = set(ids) - {r["id"] for r in rows}
    print(f"requested {len(ids)} ids + {len(dois)} dois; got {len(rows)}; new entries {len(entries)}; missing {sorted(missing)}")


if __name__ == "__main__":
    main()
