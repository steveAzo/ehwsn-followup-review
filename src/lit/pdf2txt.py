"""Extract text from papers/pdf/*.pdf into papers/txt/ (skips existing). Reports page and word counts.
Usage (from Paper5/papers): python -I ../src/lit/pdf2txt.py
"""
import glob
import os
import sys

import pymupdf


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs("txt", exist_ok=True)
    for p in sorted(glob.glob("pdf/*.pdf")):
        out = "txt/" + os.path.basename(p)[:-4] + ".txt"
        if os.path.exists(out):
            continue
        try:
            with pymupdf.open(p) as doc:
                text = "\n\f\n".join(page.get_text() for page in doc)
                pages = doc.page_count
        except Exception as e:  # noqa: BLE001
            print("BAD", p, e)
            continue
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"{pages:4d}p {len(text.split()):7d}w {os.path.basename(p)}")


if __name__ == "__main__":
    main()
