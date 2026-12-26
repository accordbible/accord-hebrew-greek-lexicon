#!/usr/bin/env python3
"""Build Simplified Chinese ABHL-SC and ABGL-SC TSVs and BibleMate .lexicon DBs via OpenCC (t2s).

Converts:
  - lexicons/ABHL_ABGL/ABHL-TC.tsv -> lexicons/ABHL_ABGL/ABHL-SC.tsv
  - lexicons/ABHL_ABGL/ABGL-TC.tsv -> lexicons/ABHL_ABGL/ABGL-SC.tsv

Compiles & syncs:
  - lexicons/lexicons/ABHL-SC.lexicon (+ /home/eliran/biblemate/data/lexicons/ABHL-SC.lexicon)
  - lexicons/lexicons/ABGL-SC.lexicon (+ /home/eliran/biblemate/data/lexicons/ABGL-SC.lexicon)
"""

import os
import re
import shutil
import sqlite3
import time
from collections import defaultdict

import opencc

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AB_DIR = os.path.join(REPO_ROOT, "lexicons", "ABHL_ABGL")
LEX_DIR = os.path.join(REPO_ROOT, "lexicons", "lexicons")
BM_LEX_DIR = "/home/eliran/biblemate/data/lexicons"


def normalize_estrong(es: str) -> str:
    es = es.strip()
    m = re.match(r"^([HG])0*(\d+[A-Za-z]?)$", es)
    if m:
        return f"{m.group(1)}{m.group(2)}"
    return es


def convert_tsv(src_tsv: str, dst_tsv: str, converter: opencc.OpenCC) -> int:
    t0 = time.time()
    tmp = dst_tsv + ".tmp"
    count = 0
    with open(src_tsv, encoding="utf-8") as fin, open(tmp, "w", encoding="utf-8") as fout:
        header = fin.readline()
        fout.write(header)
        for line in fin:
            p = line.rstrip("\n").split("\t")
            if len(p) < 4:
                continue
            sc_html = converter.convert(p[3])
            assert "\t" not in sc_html and "\n" not in sc_html, f"{p[0]}: stray tab/newline"
            p[3] = sc_html
            fout.write("\t".join(p) + "\n")
            count += 1
    os.replace(tmp, dst_tsv)
    print(f"Wrote {dst_tsv}: {count:,} Simplified Chinese entries in {time.time() - t0:.2f}s")
    return count


def compile_lexicon(tsv_path: str, db_name: str, info_title: str) -> None:
    t0 = time.time()
    out1 = os.path.join(LEX_DIR, db_name)
    out2 = os.path.join(BM_LEX_DIR, db_name)
    tmp = out1 + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)

    conn = sqlite3.connect(tmp)
    cur = conn.cursor()
    cur.execute("CREATE TABLE Lexicon (Topic NVARCHAR(100), Definition TEXT)")

    primary_rows = [("info", info_title)]
    estrong_map = defaultdict(list)

    with open(tsv_path, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            eid, es_col, html = p[0].strip(), p[1].strip(), p[3]
            primary_rows.append((eid, html))
            if es_col:
                for tok in re.split(r"[,;\s]+", es_col):
                    if tok:
                        estrong_map[normalize_estrong(tok)].append(html)

    es_rows = [(k, "<br><hr><br>".join(v)) for k, v in sorted(estrong_map.items())]
    cur.executemany("INSERT INTO Lexicon (Topic, Definition) VALUES (?, ?)", primary_rows)
    cur.executemany("INSERT INTO Lexicon (Topic, Definition) VALUES (?, ?)", es_rows)
    cur.execute("CREATE INDEX idx_topic ON Lexicon (Topic)")
    conn.commit()
    conn.close()

    os.replace(tmp, out1)
    if os.path.isdir(BM_LEX_DIR):
        shutil.copy2(out1, out2)
    sz = os.path.getsize(out1) / (1024 * 1024)
    print(
        f"Built {db_name} ({sz:.2f} MB) in {time.time() - t0:.2f}s: "
        f"{len(primary_rows) + len(es_rows):,} rows "
        f"(1 info + {len(primary_rows) - 1:,} primary + {len(es_rows):,} eStrong)"
    )
    print(f"  -> {out1}")
    if os.path.isdir(BM_LEX_DIR):
        print(f"  -> {out2}")


def main() -> None:
    converter = opencc.OpenCC("t2s")

    abhl_sc_tsv = os.path.join(AB_DIR, "ABHL-SC.tsv")
    abgl_sc_tsv = os.path.join(AB_DIR, "ABGL-SC.tsv")

    convert_tsv(os.path.join(AB_DIR, "ABHL-TC.tsv"), abhl_sc_tsv, converter)
    convert_tsv(os.path.join(AB_DIR, "ABGL-TC.tsv"), abgl_sc_tsv, converter)

    compile_lexicon(abhl_sc_tsv, "ABHL-SC.lexicon", "同心圣经希伯来文词典（简体中文版）")
    compile_lexicon(abgl_sc_tsv, "ABGL-SC.lexicon", "同心圣经希腊文词典（简体中文版）")


if __name__ == "__main__":
    main()
