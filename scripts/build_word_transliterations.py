#!/usr/bin/env python3
"""Generate word-level transliteration & pronunciation TSVs for all words in
morphology.sqlite (AHGB) and morphologyLXX.sqlite (ARLXX) using the exact same
SBL Academic + BibleMate Hybrid methodology as ABHL & ABGL.

Outputs in lexicons/ABHL_ABGL/:
  - transliteration_AHGB.tsv   (564,594 rows: OT Hebrew/Aramaic + NT Greek)
  - transliteration_ARLXX.tsv  (623,693 rows: LXX Greek)

Columns:
  WordID, Book, Chapter, Verse, FormattedWord, Transliteration, Pronunciation
"""

import os
import re
import sqlite3
import sys
import time

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))
from fix_abhl_abgl_transliteration import transliterate_greek, transliterate_hebrew

AB_DIR = os.path.join(REPO_ROOT, "lexicons", "ABHL_ABGL")
MORPH_DB = "/home/eliran/biblemate/data/morphology.sqlite"
LXX_DB = "/home/eliran/biblemate/data/morphologyLXX.sqlite"

_GRK_PUNCT_RE = re.compile(r"[.,;:·?!«»\"“”()\[\]—–]")


def clean_cell(val) -> str:
    if val is None:
        return ""
    return str(val).replace("\t", " ").replace("\r", " ").replace("\n", " ")


def build_ahgb():
    t0 = time.time()
    conn = sqlite3.connect(f"file:{MORPH_DB}?mode=ro", uri=True)
    cur = conn.cursor()
    cur.execute(
        "SELECT WordID, Book, Chapter, Verse, FormattedWord, Word "
        "FROM morphology ORDER BY rowid"
    )

    heb_cache: dict[str, tuple[str, str]] = {}
    grk_cache: dict[str, tuple[str, str]] = {}

    out_path = os.path.join(AB_DIR, "transliteration_AHGB.tsv")
    total = 0
    empty_tr = 0
    with open(out_path, "w", encoding="utf-8") as fout:
        fout.write("WordID\tBook\tChapter\tVerse\tFormattedWord\tTransliteration\tPronunciation\n")
        for wid, b, c, v, fw, w in cur:
            total += 1
            src = fw if (fw and fw.strip()) else (w or "")
            if b <= 39:
                res = heb_cache.get(src)
                if res is None:
                    res = transliterate_hebrew(src)
                    heb_cache[src] = res
            else:
                cleaned = _GRK_PUNCT_RE.sub("", src).strip()
                res = grk_cache.get(cleaned)
                if res is None:
                    res = transliterate_greek(cleaned)
                    grk_cache[cleaned] = res
            tr, pr = res
            if not tr:
                empty_tr += 1
            fout.write(f"{wid}\t{b}\t{c}\t{v}\t{clean_cell(fw)}\t{tr}\t{pr}\n")

    conn.close()
    sz_mb = os.path.getsize(out_path) / (1024 * 1024)
    print(
        f"Built {out_path} ({sz_mb:.2f} MB) in {time.time()-t0:.2f}s: "
        f"{total:,} rows (unique heb={len(heb_cache):,}, grk={len(grk_cache):,}, empty_tr={empty_tr})"
    )


def build_arlxx():
    t0 = time.time()
    conn = sqlite3.connect(f"file:{LXX_DB}?mode=ro", uri=True)
    cur = conn.cursor()
    cur.execute(
        "SELECT WordID, Book, Chapter, Verse, Source, FormattedWord, Word "
        "FROM morphology ORDER BY WordID"
    )

    grk_cache: dict[str, tuple[str, str]] = {}
    out_path = os.path.join(AB_DIR, "transliteration_ARLXX.tsv")
    total = 0
    empty_tr = 0
    with open(out_path, "w", encoding="utf-8") as fout:
        fout.write("WordID\tBook\tChapter\tVerse\tSource\tFormattedWord\tTransliteration\tPronunciation\n")
        for wid, b, c, v, src_col, fw, w in cur:
            total += 1
            src = fw if (fw and fw.strip()) else (w or "")
            cleaned = _GRK_PUNCT_RE.sub("", src).strip()
            res = grk_cache.get(cleaned)
            if res is None:
                res = transliterate_greek(cleaned)
                grk_cache[cleaned] = res
            tr, pr = res
            if not tr:
                empty_tr += 1
            fout.write(f"{wid}\t{b}\t{c}\t{v}\t{clean_cell(src_col)}\t{clean_cell(fw)}\t{tr}\t{pr}\n")

    conn.close()
    sz_mb = os.path.getsize(out_path) / (1024 * 1024)
    print(
        f"Built {out_path} ({sz_mb:.2f} MB) in {time.time()-t0:.2f}s: "
        f"{total:,} rows (unique grk={len(grk_cache):,}, empty_tr={empty_tr})"
    )


def main():
    t0 = time.time()
    build_ahgb()
    build_arlxx()
    print(f"All word-level transliterations generated in {time.time()-t0:.2f}s.")


if __name__ == "__main__":
    main()
