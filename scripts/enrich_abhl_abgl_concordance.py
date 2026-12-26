#!/usr/bin/env python3
"""Enrich ABHL & ABGL (EN, TC, SC) with ABT Semantic Dispersion & Shared-Rendering
Distinctions ("Distinguish From"), build ABT_Concordance.lexicon, and recompile
all 7 BibleMate .lexicon SQLite databases into both lexicons/lexicons/ and
/home/eliran/biblemate/data/lexicons/.

Idempotent: strips any prior ABT Semantic Dispersion block before re-inserting.
"""

import html
import os
import re
import sqlite3
import time
from collections import defaultdict

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ABHL_DIR = os.path.join(REPO_ROOT, "lexicons", "ABHL_ABGL")
CONC_DIR = os.path.join(REPO_ROOT, "lexicons", "ABL_concordance")
OUT_LEX_DIRS = [
    os.path.join(REPO_ROOT, "lexicons", "lexicons"),
    "/home/eliran/biblemate/data/lexicons",
]

BOOK_NUM = {
    "Gen": 1, "Exod": 2, "Lev": 3, "Num": 4, "Deut": 5, "Josh": 6, "Judg": 7, "Ruth": 8,
    "1Sam": 9, "2Sam": 10, "1Kgs": 11, "2Kgs": 12, "1Chr": 13, "2Chr": 14, "Ezra": 15, "Neh": 16,
    "Esth": 17, "Job": 18, "Ps": 19, "Prov": 20, "Eccl": 21, "Song": 22, "Isa": 23, "Jer": 24,
    "Lam": 25, "Ezek": 26, "Dan": 27, "Hos": 28, "Joel": 29, "Amos": 30, "Obad": 31, "Jonah": 32,
    "Mic": 33, "Nah": 34, "Hab": 35, "Zeph": 36, "Hag": 37, "Zech": 38, "Mal": 39,
    "Matt": 40, "Mark": 41, "Luke": 42, "John": 43, "Acts": 44, "Rom": 45, "1Cor": 46, "2Cor": 47,
    "Gal": 48, "Eph": 49, "Phil": 50, "Col": 51, "1Thess": 52, "2Thess": 53, "1Tim": 54, "2Tim": 55,
    "Titus": 56, "Phlm": 57, "Heb": 58, "Jas": 59, "1Pet": 60, "2Pet": 61, "1John": 62, "2John": 63,
    "3John": 64, "Jude": 65, "Rev": 66,
}

STOP_TERMS = frozenset({
    "the", "a", "an", "and", "or", "but", "for", "nor", "so", "yet", "of", "in", "to", "on", "at",
    "by", "from", "with", "into", "unto", "upon", "about", "as", "is", "are", "was", "were", "be",
    "been", "being", "am", "have", "has", "had", "do", "does", "did", "will", "shall", "would",
    "should", "may", "might", "can", "could", "must", "not", "no", "he", "she", "it", "they", "we",
    "you", "i", "me", "him", "her", "us", "them", "my", "your", "his", "its", "our", "their",
    "this", "that", "these", "those", "who", "whom", "which", "what", "there", "here", "then",
    "when", "where", "if", "than", "also", "all", "one", "out", "up", "down", "over", "off",
})
FUNC_POS = frozenset({"Preposition", "Conjunction", "Pronoun", "Article", "Particle", "Interjection", "Proper Noun"})

_PRIOR_BLOCK_RE = re.compile(
    r"<p><b>(?:ABT Semantic Dispersion:|同心聖經語義離散度（ABT）：|同心圣经语义离散度（ABT）：)</b>.*?</p>",
    re.DOTALL,
)
_REF_RE = re.compile(r"^([123]?[A-Za-z]+)\s+(\d+):(\d+)$")


def entropy_tier(h: float, lang: str) -> str:
    if h == 0.0:
        return {"en": "Monosemous / 100% consistent", "tc": "單義／100%一致", "sc": "单义／100%一致"}[lang]
    if h < 1.5:
        return {"en": "Low dispersion", "tc": "低離散度", "sc": "低离散度"}[lang]
    if h < 3.0:
        return {"en": "Moderate dispersion", "tc": "中等離散度", "sc": "中等离散度"}[lang]
    return {"en": "High polysemy / context-dependent", "tc": "高度多義／高度依賴語境", "sc": "高度多义／高度依赖语境"}[lang]


def ref_to_html(ref_str: str) -> str:
    m = _REF_RE.match(ref_str.strip())
    if not m:
        return html.escape(ref_str)
    b = BOOK_NUM.get(m.group(1))
    if not b:
        return html.escape(ref_str)
    return f'<ref onclick="bcv({b},{int(m.group(2))},{int(m.group(3))})">{html.escape(ref_str)}</ref>'


def entry_link_html(eid: str, lex: str, translit: str, pct: float) -> str:
    if eid.startswith("ABHL"):
        return f'<heb><entry onclick="abhlid(\'{eid}\')">{html.escape(lex)}</entry></heb> (<i>{html.escape(translit)}</i>, {pct:.1f}%)'
    return f'<grk><entry onclick="abglid(\'{eid}\')">{html.escape(lex)}</entry></grk> (<i>{html.escape(translit)}</i>, {pct:.1f}%)'


def load_concordance_data():
    disp = {}
    with open(os.path.join(CONC_DIR, "source_to_target_dispersion.tsv"), encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            eid = p[0]
            disp[eid] = {
                "testament": p[1],
                "pos": p[2],
                "lexeme": p[3],
                "translit": p[4],
                "es": p[5],
                "total": int(p[6]),
                "trans_tot": int(p[7]),
                "uniq_c": int(p[9]),
                "uniq_raw": int(p[10]),
                "h": float(p[11]),
                "h_norm": float(p[12]),
                "eff": float(p[13]),
                "top_r": p[14],
                "top_pct": p[15],
            }

    # Load pairs for peer lookup and reverse concordance
    term_peers = defaultdict(list)  # term -> list of (eid, pos, lex, translit, es, count, p_ts, p_st, refs)
    entry_top_terms = defaultdict(list)  # eid -> list of (term, count, p_ts, p_st)
    with open(os.path.join(CONC_DIR, "source_target_pairs.tsv"), encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            eid, test, pos, lex, tr, es, term = p[0], p[1], p[2], p[3], p[4], p[5], p[6]
            cnt, p_ts, p_st, refs = int(p[7]), float(p[8]), float(p[9]), p[10]
            term_peers[term].append((eid, test, pos, lex, tr, es, cnt, p_ts, p_st, refs))
            entry_top_terms[eid].append((term, cnt, p_ts, p_st))

    for term in term_peers:
        term_peers[term].sort(key=lambda x: (-x[6], x[0]))
    for eid in entry_top_terms:
        entry_top_terms[eid].sort(key=lambda x: (-x[1], x[0]))

    return disp, term_peers, entry_top_terms


def build_enrichment_html(eid: str, lang: str, disp: dict, term_peers: dict, entry_top_terms: dict) -> str:
    d = disp.get(eid)
    if not d or d["trans_tot"] < 2:
        return ""
    tier = entropy_tier(d["h"], lang)
    top_r = html.escape(d["top_r"])
    if lang == "en":
        s = (
            f"<p><b>ABT Semantic Dispersion:</b> <i>{tier}</i> "
            f"(<i>H</i> = {d['h']:.2f} bits; {d['uniq_c']} canonical renderings, "
            f"effective 2<sup><i>H</i></sup> = {d['eff']:.1f}; top: <i>{top_r}</i> {d['top_pct']})."
        )
    elif lang == "tc":
        s = (
            f"<p><b>同心聖經語義離散度（ABT）：</b><i>{tier}</i>"
            f"（<i>H</i> = {d['h']:.2f} bits；{d['uniq_c']} 種規範譯法，"
            f"有效譯法數 2<sup><i>H</i></sup> = {d['eff']:.1f}；最常見：<i>{top_r}</i> {d['top_pct']}）。"
        )
    else:
        s = (
            f"<p><b>同心圣经语义离散度（ABT）：</b><i>{tier}</i>"
            f"（<i>H</i> = {d['h']:.2f} bits；{d['uniq_c']} 种规范译法，"
            f"有效译法数 2<sup><i>H</i></sup> = {d['eff']:.1f}；最常见：<i>{top_r}</i> {d['top_pct']}）。"
        )

    # Add "Distinguish From" for content words sharing a meaningful primary ABT rendering
    if d["pos"] not in FUNC_POS:
        dist_bits = []
        for term, cnt, p_ts, p_st in entry_top_terms.get(eid, [])[:2]:
            if cnt < 2 or p_ts < 0.15 or term in STOP_TERMS or len(term) < 3:
                continue
            peers = [
                pr for pr in term_peers.get(term, [])
                if pr[0] != eid and pr[6] >= 2 and pr[8] >= 0.02 and pr[2] not in FUNC_POS
            ][:4]
            if not peers:
                continue
            peer_str = ", ".join(entry_link_html(pr[0], pr[3], pr[4], pr[8] * 100.0) for pr in peers)
            t_esc = html.escape(term)
            if lang == "en":
                dist_bits.append(f"<i>&ldquo;{t_esc}&rdquo;</i> ({p_st*100:.1f}% of ABT) also renders {peer_str}")
            elif lang == "tc":
                dist_bits.append(f"<i>「{t_esc}」</i>（佔 ABT {p_st*100:.1f}%）亦譯自 {peer_str}")
            else:
                dist_bits.append(f"<i>“{t_esc}”</i>（占 ABT {p_st*100:.1f}%）亦译自 {peer_str}")
        if dist_bits:
            if lang == "en":
                s += "<br><b>Distinguish From (Shared ABT Renderings):</b> " + "; ".join(dist_bits) + "."
            elif lang == "tc":
                s += "<br><b>易混同義詞對照（同心聖經共用譯詞）：</b>" + "；".join(dist_bits) + "。"
            else:
                s += "<br><b>易混同义词对照（同心圣经共用译词）：</b>" + "；".join(dist_bits) + "。"

    return s + "</p>"


def enrich_tsv(fname: str, lang: str, disp: dict, term_peers: dict, entry_top_terms: dict) -> tuple[int, int]:
    path = os.path.join(ABHL_DIR, fname)
    anchor_pat = {
        "en": re.compile(r"(<p><b>Accord Bible Contextual Renderings:</b>.*?</p>)", re.DOTALL),
        "tc": re.compile(r"(<p><b>同心聖經語境譯法：</b>.*?</p>)", re.DOTALL),
        "sc": re.compile(r"(<p><b>同心圣经语境译法：</b>.*?</p>)", re.DOTALL),
    }[lang]
    xref_pat = {
        "en": "<p><b>Cross-References:</b>",
        "tc": "<p><b>交叉參考：</b>",
        "sc": "<p><b>交叉参考：</b>",
    }[lang]

    with open(path, encoding="utf-8") as f:
        lines = f.readlines()

    out_lines = [lines[0]]
    enriched = 0
    with_dist = 0
    for line in lines[1:]:
        p = line.rstrip("\r\n").split("\t")
        if len(p) < 4:
            out_lines.append(line)
            continue
        eid, content = p[0].strip(), p[3]
        content = _PRIOR_BLOCK_RE.sub("", content)
        block = build_enrichment_html(eid, lang, disp, term_peers, entry_top_terms)
        if block:
            enriched += 1
            if "Distinguish From" in block or "易混同" in block:
                with_dist += 1
            m = anchor_pat.search(content)
            if m:
                content = content[: m.end()] + block + content[m.end():]
            elif xref_pat in content:
                idx = content.index(xref_pat)
                content = content[:idx] + block + content[idx:]
            else:
                content = content + block
        p[3] = content
        out_lines.append("\t".join(p) + "\n")

    with open(path, "w", encoding="utf-8") as f:
        f.writelines(out_lines)
    return enriched, with_dist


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


def build_abt_concordance_lexicon(term_peers: dict) -> int:
    records = [("info", "AccordBible Translation Reverse Concordance (ABT English to Hebrew & Greek)")]
    seen = {"info"}

    with open(os.path.join(CONC_DIR, "target_to_source_convergence.tsv"), encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            term = p[0]
            tot, ot_c, nt_c = int(p[1]), int(p[2]), int(p[3])
            uniq_s, uniq_ot, uniq_nt = int(p[4]), int(p[5]), int(p[6])
            h, h_norm, eff = float(p[7]), float(p[8]), float(p[9])
            if not term or term in seen:
                continue
            seen.add(term)

            scope = []
            if ot_c:
                scope.append(f"OT: {ot_c:,}×")
            if nt_c:
                scope.append(f"NT: {nt_c:,}×")
            parts = [
                f"<p><b>{html.escape(term)}</b> — <b>{tot:,}×</b> in ABT ({' · '.join(scope)})</p>",
                f"<p><b>Source Convergence:</b> <b>{uniq_s}</b> distinct source {'lemma' if uniq_s == 1 else 'lemmas'} "
                f"({uniq_ot} OT · {uniq_nt} NT) · Convergence Entropy <i>H</i> = {h:.2f} bits "
                f"(Effective sources 2<sup><i>H</i></sup> = {eff:.1f}).</p>",
            ]
            items = []
            for eid, test, pos, lex, tr, es, cnt, p_ts, p_st, refs in term_peers.get(term, [])[:25]:
                if eid.startswith("ABHL"):
                    link = f'<heb><entry onclick="abhlid(\'{eid}\')">{html.escape(lex)}</entry></heb>'
                else:
                    link = f'<grk><entry onclick="abglid(\'{eid}\')">{html.escape(lex)}</entry></grk>'
                es_links = ", ".join(f'<entry onclick="lex(\'{x.strip()}\')">{html.escape(x.strip())}</entry>' for x in es.split(",") if x.strip())
                ref_links = ", ".join(ref_to_html(r) for r in refs.split(",") if r.strip())
                li = f"<li>{link} (<i>{html.escape(tr)}</i> · {test} {html.escape(pos)} · {es_links}) — <b>{p_st*100:.1f}%</b> ({cnt:,}×)"
                if ref_links:
                    li += f": {ref_links}"
                li += "</li>"
                items.append(li)
            if items:
                parts.append("<ul>" + "".join(items) + "</ul>")
            records.append((term, "".join(parts)))

    for d in OUT_LEX_DIRS:
        os.makedirs(d, exist_ok=True)
        outp = os.path.join(d, "ABT_Concordance.lexicon")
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
    disp, term_peers, entry_top_terms = load_concordance_data()
    print(f"Loaded concordance data ({len(disp)} lemmas, {len(term_peers)} concepts) in {time.time()-t0:.2f}s")

    targets = [
        ("ABHL.tsv", "en", "AccordBible Hebrew Lexicon", "ABHL.lexicon"),
        ("ABHL-TC.tsv", "tc", "AccordBible Hebrew Lexicon (Traditional Chinese)", "ABHL-TC.lexicon"),
        ("ABHL-SC.tsv", "sc", "AccordBible Hebrew Lexicon (Simplified Chinese)", "ABHL-SC.lexicon"),
        ("ABGL.tsv", "en", "AccordBible Greek Lexicon", "ABGL.lexicon"),
        ("ABGL-TC.tsv", "tc", "AccordBible Greek Lexicon (Traditional Chinese)", "ABGL-TC.lexicon"),
        ("ABGL-SC.tsv", "sc", "AccordBible Greek Lexicon (Simplified Chinese)", "ABGL-SC.lexicon"),
    ]
    for fname, lang, title, out_lex in targets:
        enr, wd = enrich_tsv(fname, lang, disp, term_peers, entry_top_terms)
        n_rows = compile_sqlite_lexicon(os.path.join(ABHL_DIR, fname), title, out_lex)
        print(f"  {fname:12s} -> enriched={enr:5d} (with Distinguish From={wd:4d}) | compiled {out_lex:16s} ({n_rows} rows)")

    n_conc = build_abt_concordance_lexicon(term_peers)
    print(f"Built ABT_Concordance.lexicon: {n_conc} rows in both output dirs ({time.time()-t0:.2f}s total)")


if __name__ == "__main__":
    main()
