#!/usr/bin/env python3
"""Add lightweight BibleMate interactive searchBook(...) and searchCode(...) links
to ABHL & ABGL (EN, TC, SC) and recompile all 6 .lexicon SQLite databases.

Conventions:
  - OT Hebrew/Aramaic (ABHL): uses ABHL... LexicalEntry ID from latest_morphology/morphology.sqlite
  - NT Greek (ABGL):          uses ABGL... LexicalEntry ID from latest_morphology/morphology.sqlite
  - Only links NT/OT canonical books (Books 1-66) present in morphology.sqlite.
  - Idempotent: strips previously added searchBook/searchCode links before re-applying.
"""

import os
import re
import sqlite3
import time
from collections import Counter, defaultdict

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ABHL_DIR = os.path.join(REPO_ROOT, "lexicons", "ABHL_ABGL")
MORPH_DB = os.path.join(REPO_ROOT, "latest_morphology", "morphology.sqlite")
OUT_LEX_DIRS = [
    os.path.join(REPO_ROOT, "lexicons", "lexicons"),
    "/home/eliran/biblemate/data/lexicons",
]

# Canonical English book abbreviations recognized by BibleMate's searchBook()
OT_BOOKS = {
    "Gen", "Exod", "Lev", "Num", "Deut", "Josh", "Judg", "Ruth",
    "1Sam", "2Sam", "1Kgs", "2Kgs", "1Chr", "2Chr", "Ezra", "Neh",
    "Esth", "Job", "Ps", "Prov", "Eccl", "Song", "Isa", "Jer",
    "Lam", "Ezek", "Dan", "Hos", "Joel", "Amos", "Obad", "Jonah",
    "Mic", "Nah", "Hab", "Zeph", "Hag", "Zech", "Mal",
}
NT_BOOKS = {
    "Matt", "Mark", "Luke", "John", "Acts", "Rom", "1Cor", "2Cor",
    "Gal", "Eph", "Phil", "Col", "1Thess", "2Thess", "1Tim", "2Tim",
    "Titus", "Phlm", "Heb", "Jas", "1Pet", "2Pet", "1John", "2John",
    "3John", "Jude", "Rev",
}
ALL_CANON_BOOKS = OT_BOOKS | NT_BOOKS

# Map TC & SC book abbreviations back to BibleMate's English book abbreviations
CN_TO_EN_BOOK = {
    "創": "Gen", "创": "Gen", "出": "Exod", "利": "Lev", "民": "Num", "申": "Deut",
    "書": "Josh", "书": "Josh", "士": "Judg", "得": "Ruth",
    "撒上": "1Sam", "撒下": "2Sam", "王上": "1Kgs", "王下": "2Kgs",
    "代上": "1Chr", "代下": "2Chr", "拉": "Ezra", "尼": "Neh", "斯": "Esth",
    "伯": "Job", "詩": "Ps", "诗": "Ps", "箴": "Prov", "傳": "Eccl", "传": "Eccl",
    "歌": "Song", "賽": "Isa", "赛": "Isa", "耶": "Jer", "哀": "Lam",
    "結": "Ezek", "结": "Ezek", "但": "Dan", "何": "Hos", "珥": "Joel",
    "摩": "Amos", "俄": "Obad", "拿": "Jonah", "彌": "Mic", "弥": "Mic",
    "鴻": "Nah", "鸿": "Nah", "哈": "Hab", "番": "Zeph", "該": "Hag", "该": "Hag",
    "亞": "Zech", "亚": "Zech", "瑪": "Mal", "玛": "Mal",
    "太": "Matt", "可": "Mark", "路": "Luke", "約": "John", "约": "John",
    "徒": "Acts", "使徒行傳": "Acts", "使徒行传": "Acts",
    "羅": "Rom", "罗": "Rom", "林前": "1Cor", "林後": "2Cor", "林后": "2Cor",
    "加": "Gal", "弗": "Eph", "腓": "Phil", "西": "Col",
    "帖前": "1Thess", "帖後": "2Thess", "帖后": "2Thess",
    "提前": "1Tim", "提後": "2Tim", "提后": "2Tim",
    "多": "Titus", "門": "Phlm", "门": "Phlm", "來": "Heb", "来": "Heb",
    "雅": "Jas", "彼前": "1Pet", "彼後": "2Pet", "彼后": "2Pet",
    "約一": "1John", "约一": "1John", "約二": "2John", "约二": "2John",
    "約三": "3John", "约三": "3John", "猶": "Jude", "犹": "Jude", "啟": "Rev", "启": "Rev",
}

_STRIP_SEARCHBOOK_RE = re.compile(r'<ref onclick="searchBook\([^"]+\)">([^<]+)</ref>')
_STRIP_SEARCHCODE_RE = re.compile(r'\s*\[<ref onclick="searchCode\([^"]+\)">[^<]+</ref>\]')
_PRIMARY_BOOKS_RE = re.compile(r"(<b>(?:Primary Books:|主要書卷：|主要书卷：)</b>\s*)([^<]+)")
_BOOK_ITEM_RE = re.compile(r"([123]?[A-Za-z\u4e00-\u9fff]+)(\s*\(\d[\d,]*\))")
_LI_RE = re.compile(r"(<li><b>([^<]+)</b>\s*\((\d[\d,]*)×\))")
_WORD_TAG_RE = re.compile(r"<(?:heb|grk)>([^<]+)</(?:heb|grk)>")


def load_morphology_indices():
    """Map ABHL# -> ABHL# and ABGL# -> ABGL#, plus (key, surface_word) -> top MorphologyCode."""
    abhl_key = {}
    abgl_key = {}
    word_to_mc_ot = defaultdict(Counter)
    word_to_mc_nt = defaultdict(Counter)

    conn = sqlite3.connect(f"file:{MORPH_DB}?mode=ro", uri=True)
    for book, word, fw, le, mc in conn.execute(
        "SELECT Book, Word, FormattedWord, LexicalEntry, MorphologyCode FROM morphology"
    ):
        mc = (mc or "").strip()
        aid = (le or "").strip().rstrip(",").split(",")[0].strip()
        if not aid:
            continue
        if book <= 39 and aid.startswith("ABHL"):
            abhl_key[aid] = aid
            if mc:
                for w in (word, fw):
                    if w:
                        word_to_mc_ot[(aid, w)][mc] += 1
        elif book >= 40 and aid.startswith("ABGL"):
            abgl_key[aid] = aid
            if mc:
                for w in (word, fw):
                    if w:
                        word_to_mc_nt[(aid, w)][mc] += 1
    conn.close()

    return abhl_key, abgl_key, word_to_mc_ot, word_to_mc_nt


def process_tsv(fname: str, is_ot: bool, lang: str, key_map: dict, word_to_mc: dict) -> tuple[int, int]:
    path = os.path.join(ABHL_DIR, fname)
    valid_books = OT_BOOKS if is_ot else NT_BOOKS
    search_label = "search" if lang == "en" else ("搜尋" if lang == "tc" else "搜寻")

    with open(path, encoding="utf-8") as f:
        lines = f.readlines()

    out_lines = [lines[0]]
    book_links = 0
    code_links = 0

    for line in lines[1:]:
        p = line.rstrip("\r\n").split("\t")
        if len(p) < 4:
            out_lines.append(line)
            continue
        eid, content = p[0].strip(), p[3]
        # Idempotent strip
        content = _STRIP_SEARCHBOOK_RE.sub(r"\1", content)
        content = _STRIP_SEARCHCODE_RE.sub("", content)

        skey = key_map.get(eid)
        if skey:
            # 1. Add searchBook(skey, en_book) links inside Primary Books:
            def repl_books(m):
                nonlocal book_links
                prefix, body = m.group(1), m.group(2)

                def repl_one(bm):
                    nonlocal book_links
                    disp, cnt_part = bm.group(1), bm.group(2)
                    en = disp if disp in ALL_CANON_BOOKS else CN_TO_EN_BOOK.get(disp)
                    if en and en in valid_books:
                        book_links += 1
                        return f'<ref onclick="searchBook(\'{skey}\',\'{en}\')">{disp}</ref>{cnt_part}'
                    return bm.group(0)

                return prefix + _BOOK_ITEM_RE.sub(repl_one, body)

            content = _PRIMARY_BOOKS_RE.sub(repl_books, content)

            # 2. Add searchCode(skey, morphCode) on paradigm <li> items matched via attested word forms
            def repl_li(m):
                nonlocal code_links
                full_li = m.group(0)
                idx_start = m.start()
                seg_end = content.find("</li>", m.end())
                if seg_end == -1:
                    return full_li
                seg = content[m.end():seg_end]
                # Collect attested surface forms from <heb>/<grk> tags in this <li>
                mc_votes = Counter()
                for wm in _WORD_TAG_RE.finditer(seg):
                    w = wm.group(1).strip()
                    if (eid, w) in word_to_mc:
                        mc_votes.update(word_to_mc[(eid, w)])
                if not mc_votes:
                    return full_li
                top_mc = mc_votes.most_common(1)[0][0]
                if "'" in top_mc or '"' in top_mc:
                    return full_li
                code_links += 1
                return f'{full_li} [<ref onclick="searchCode(\'{skey}\',\'{top_mc}\')">{search_label}</ref>]'

            content = _LI_RE.sub(repl_li, content)

        p[3] = content
        out_lines.append("\t".join(p) + "\n")

    with open(path, "w", encoding="utf-8") as f:
        f.writelines(out_lines)
    return book_links, code_links


def compile_sqlite_lexicon(tsv_path: str, title: str, out_name: str) -> int:
    records = [("info", title)]
    seen = {"info"}
    es_map = defaultdict(list)
    with open(tsv_path, encoding="utf-8") as f:
        f.readline()
        for line in f:
            cols = line.rstrip("\r\n").split("\t")
            if len(cols) < 4:
                continue
            lid, es_raw, content = cols[0].strip(), cols[1].strip(), cols[3]
            if lid and lid not in seen:
                records.append((lid, content))
                seen.add(lid)
            for tok in es_raw.split(","):
                es = re.sub(r"^([HG])0+(\d+)", r"\1\2", tok.strip())
                if es:
                    es_map[es].append(content)
    for es, cs in es_map.items():
        if es not in seen:
            records.append((es, "<br><hr><br>".join(dict.fromkeys(cs))))
            seen.add(es)

    for d in OUT_LEX_DIRS:
        os.makedirs(d, exist_ok=True)
        outp = os.path.join(d, out_name)
        if os.path.exists(outp):
            os.remove(outp)
        conn = sqlite3.connect(outp)
        conn.execute("CREATE TABLE Lexicon (Topic NVARCHAR(100), Definition TEXT)")
        conn.executemany("INSERT INTO Lexicon (Topic, Definition) VALUES (?, ?)", records)
        conn.execute("CREATE INDEX idx_topic ON Lexicon (Topic)")
        conn.commit()
        conn.close()
    return len(records)


def main():
    t0 = time.time()
    abhl_key, abgl_key, w2mc_ot, w2mc_nt = load_morphology_indices()
    print(f"Loaded morphology indices in {time.time()-t0:.2f}s: ABHL={len(abhl_key)} IDs, ABGL={len(abgl_key)} IDs")

    targets = [
        ("ABHL.tsv", True, "en", "AccordBible Hebrew Lexicon", "ABHL.lexicon", abhl_key, w2mc_ot),
        ("ABHL-TC.tsv", True, "tc", "同心聖經希伯來文詞典（繁體中文版）", "ABHL-TC.lexicon", abhl_key, w2mc_ot),
        ("ABHL-SC.tsv", True, "sc", "同心圣经希伯来文词典（简体中文版）", "ABHL-SC.lexicon", abhl_key, w2mc_ot),
        ("ABGL.tsv", False, "en", "AccordBible Greek Lexicon", "ABGL.lexicon", abgl_key, w2mc_nt),
        ("ABGL-TC.tsv", False, "tc", "同心聖經希臘文詞典（繁體中文版）", "ABGL-TC.lexicon", abgl_key, w2mc_nt),
        ("ABGL-SC.tsv", False, "sc", "同心圣经希腊文词典（简体中文版）", "ABGL-SC.lexicon", abgl_key, w2mc_nt),
    ]
    for fname, is_ot, lang, title, out_lex, kmap, w2mc in targets:
        bl, cl = process_tsv(fname, is_ot, lang, kmap, w2mc)
        n_rows = compile_sqlite_lexicon(os.path.join(ABHL_DIR, fname), title, out_lex)
        print(f"  {fname:12s} | searchBook={bl:6d} | searchCode={cl:6d} | compiled {out_lex} ({n_rows} rows)")
    print(f"Done in {time.time()-t0:.2f}s.")


if __name__ == "__main__":
    main()
