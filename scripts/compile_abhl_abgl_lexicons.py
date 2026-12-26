#!/usr/bin/env python3
"""Compile ABHL.lexicon and ABGL.lexicon from upgraded ABHL.tsv and ABGL.tsv.

Builds BibleMate SQLite `.lexicon` databases containing:
  - `info` metadata row
  - Every primary `ABHL#` / `ABGL#` entry
  - Every normalized `eStrong` (`H...` / `G...`) entry (joining multiple
    matching entries with `<br><hr><br>`)

Writes compiled `.lexicon` files to both:
  1. `<repo>/lexicons/lexicons/`
  2. `<BIBLEMATE_DATA>/data/lexicons/` (default `/home/eliran/biblemate/data/lexicons/`)
"""

import argparse
import os
import re
import shutil
import sqlite3
import time
from collections import defaultdict

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SRC_DIR = os.path.join(REPO_ROOT, "lexicons", "ABHL_ABGL")
DEFAULT_REPO_OUT = os.path.join(REPO_ROOT, "lexicons", "lexicons")
DEFAULT_DATA_OUT = os.path.join(
    os.environ.get("BIBLEMATE_DATA", os.path.expanduser("~/biblemate")),
    "data",
    "lexicons",
)

LEXICON_SPECS = [
    ("ABHL", "ABHL.tsv", "AccordBible Hebrew Lexicon"),
    ("ABGL", "ABGL.tsv", "AccordBible Greek Lexicon"),
]

_LEADING_ZERO_RE = re.compile(r"^([HG])0+(\d+)")


def normalize_strong(code: str) -> str:
    return _LEADING_ZERO_RE.sub(r"\1\2", code.strip())


def compile_lexicon(
    name: str,
    tsv_path: str,
    info_title: str,
    out_dirs: list[str],
) -> None:
    t0 = time.time()
    if not os.path.isfile(tsv_path):
        raise FileNotFoundError(f"Source TSV not found: {tsv_path}")

    records: list[tuple[str, str]] = [("info", info_title)]
    seen_topics: set[str] = {"info"}
    estrong_map: dict[str, list[str]] = defaultdict(list)
    primary_count = 0

    with open(tsv_path, encoding="utf-8") as f:
        header = f.readline()  # skip header row
        if not header:
            raise ValueError(f"Empty TSV file: {tsv_path}")
        for line_no, line in enumerate(f, start=2):
            line = line.rstrip("\r\n")
            if not line:
                continue
            cols = line.split("\t")
            if len(cols) < 4:
                continue
            lex_id = cols[0].strip()
            estrong_raw = cols[1].strip()
            content = cols[3].strip()

            if lex_id and lex_id not in seen_topics:
                records.append((lex_id, content))
                seen_topics.add(lex_id)
                primary_count += 1

            if estrong_raw:
                for token in estrong_raw.split(","):
                    es = normalize_strong(token)
                    if es:
                        estrong_map[es].append(content)

    estrong_count = 0
    for es, contents in estrong_map.items():
        if es not in seen_topics:
            if len(contents) == 1:
                combined = contents[0]
            else:
                combined = "<br><hr><br>".join(dict.fromkeys(contents))
            records.append((es, combined))
            seen_topics.add(es)
            estrong_count += 1

    # Build SQLite DB in first output directory, then copy to any additional directories
    first_dir = out_dirs[0]
    os.makedirs(first_dir, exist_ok=True)
    primary_out = os.path.join(first_dir, f"{name}.lexicon")
    tmp_out = primary_out + ".tmp"
    if os.path.exists(tmp_out):
        os.remove(tmp_out)

    conn = sqlite3.connect(tmp_out)
    cur = conn.cursor()
    cur.execute("CREATE TABLE Lexicon (Topic NVARCHAR(100), Definition TEXT)")
    cur.executemany("INSERT INTO Lexicon (Topic, Definition) VALUES (?, ?)", records)
    cur.execute("CREATE INDEX idx_topic ON Lexicon (Topic)")
    conn.commit()
    conn.close()
    os.replace(tmp_out, primary_out)

    written_paths = [primary_out]
    for extra_dir in out_dirs[1:]:
        if os.path.abspath(extra_dir) == os.path.abspath(first_dir):
            continue
        os.makedirs(extra_dir, exist_ok=True)
        dest = os.path.join(extra_dir, f"{name}.lexicon")
        tmp_dest = dest + ".tmp"
        shutil.copy2(primary_out, tmp_dest)
        os.replace(tmp_dest, dest)
        written_paths.append(dest)

    size_mb = os.path.getsize(primary_out) / (1024 * 1024)
    dt = time.time() - t0
    print(
        f"Built {name}.lexicon ({size_mb:.2f} MB) in {dt:.2f}s: "
        f"{len(records):,} total rows (1 info + {primary_count:,} {name}# + {estrong_count:,} eStrong)"
    )
    for p in written_paths:
        print(f"  -> {p}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--src",
        default=DEFAULT_SRC_DIR,
        help="Directory containing ABHL.tsv and ABGL.tsv (default: lexicons/ABHL_ABGL)",
    )
    parser.add_argument(
        "--out-dirs",
        nargs="+",
        default=[DEFAULT_REPO_OUT, DEFAULT_DATA_OUT],
        help="Output directories to write ABHL.lexicon and ABGL.lexicon into",
    )
    args = parser.parse_args()

    t_start = time.time()
    for name, tsv_name, title in LEXICON_SPECS:
        compile_lexicon(name, os.path.join(args.src, tsv_name), title, args.out_dirs)
    print(f"Done in {time.time() - t_start:.2f}s.")


if __name__ == "__main__":
    main()
