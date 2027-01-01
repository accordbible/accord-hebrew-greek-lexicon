#!/usr/bin/env python3
"""Upgrade ABHL, ABGL, ABHL-TC, and ABGL-TC directly from the four Jan 1 WSD TSVs:
  - lexicons/ABHL_ABGL/morphology_refined.tsv
  - lexicons/ABHL_ABGL/morphology_tc.tsv
  - lexicons/ABHL_ABGL/morphologyLXX_refined.tsv
  - lexicons/ABHL_ABGL/morphologyLXX_tc.tsv

Implements all 4 lexicon content upgrades (idempotently, preserving all existing
interactive links, dispersion blocks, paradigms, onomastics, and cross-references):
  1. Replace static `Corpus Renderings:` with real `GlossContextSpecificConcise`
     counts in EN (ABHL/ABGL) and add/update `語料譯法：` in TC (ABHL-TC/ABGL-TC).
  2. Inject quantitative sense frequencies (`[N×, P%; <ref>...]`) into numbered
     senses of `Lexical Analysis:` / `詞義分析：` from `GlossContextSpecificSenseTag`.
  3. Refresh `Accord Bible Contextual Renderings:` / `同心聖經語境譯法：` from
     the latest cleaned `TranslationContextualSense`.
  4. Upgrade `LXX → NT Bridge:` / `七十士譯本 → 新約語義橋接：` in ABGL / ABGL-TC
     using dominant `GlossContextSpecificConcise` and `GlossContextSpecificSenseTag`
     in LXX vs. NT.
  5. Recompile ABHL.lexicon, ABGL.lexicon, ABHL-TC.lexicon, ABGL-TC.lexicon
     (and invoke scripts/build_abhl_abgl_sc.py for ABHL-SC / ABGL-SC) synced to
     both `lexicons/lexicons/` and `/home/eliran/biblemate/data/lexicons/`.
"""

import html
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from collections import Counter, defaultdict

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AB_DIR = os.path.join(REPO_ROOT, "lexicons", "ABHL_ABGL")
LEX_DIR = os.path.join(REPO_ROOT, "lexicons", "lexicons")
BM_LEX_DIR = os.path.join(
    os.environ.get("BIBLEMATE_DATA", os.path.expanduser("~/biblemate")),
    "data",
    "lexicons",
)

WSD_EN = os.path.join(AB_DIR, "morphology_refined.tsv")
WSD_TC = os.path.join(AB_DIR, "morphology_tc.tsv")
WSD_LXX_EN = os.path.join(AB_DIR, "morphologyLXX_refined.tsv")
WSD_LXX_TC = os.path.join(AB_DIR, "morphologyLXX_tc.tsv")

BOOK_ABBR_EN = {
    1: "Gen", 2: "Exod", 3: "Lev", 4: "Num", 5: "Deut", 6: "Josh", 7: "Judg", 8: "Ruth",
    9: "1Sam", 10: "2Sam", 11: "1Kgs", 12: "2Kgs", 13: "1Chr", 14: "2Chr", 15: "Ezra", 16: "Neh",
    17: "Esth", 18: "Job", 19: "Ps", 20: "Prov", 21: "Eccl", 22: "Song", 23: "Isa", 24: "Jer",
    25: "Lam", 26: "Ezek", 27: "Dan", 28: "Hos", 29: "Joel", 30: "Amos", 31: "Obad", 32: "Jonah",
    33: "Mic", 34: "Nah", 35: "Hab", 36: "Zeph", 37: "Hag", 38: "Zech", 39: "Mal",
    40: "Matt", 41: "Mark", 42: "Luke", 43: "John", 44: "Acts", 45: "Rom", 46: "1Cor", 47: "2Cor",
    48: "Gal", 49: "Eph", 50: "Phil", 51: "Col", 52: "1Thess", 53: "2Thess", 54: "1Tim", 55: "2Tim",
    56: "Titus", 57: "Phlm", 58: "Heb", 59: "Jas", 60: "1Pet", 61: "2Pet", 62: "1John", 63: "2John",
    64: "3John", 65: "Jude", 66: "Rev",
    70: "Bar", 72: "PrAzar", 73: "Bel", 75: "Sus", 76: "1Esdr", 77: "1Esdr", 78: "AddEsth",
    79: "EpJer", 80: "Jdt", 81: "1Macc", 82: "2Macc", 83: "3Macc", 84: "4Macc", 85: "PrMan",
    87: "Sir", 88: "Tob", 89: "Wis", 90: "PsSol", 91: "Od",
}

BOOK_ABBR_TC = {
    1: "創", 2: "出", 3: "利", 4: "民", 5: "申", 6: "書", 7: "士", 8: "得",
    9: "撒上", 10: "撒下", 11: "王上", 12: "王下", 13: "代上", 14: "代下", 15: "拉", 16: "尼",
    17: "斯", 18: "伯", 19: "詩", 20: "箴", 21: "傳", 22: "歌", 23: "賽", 24: "耶",
    25: "哀", 26: "結", 27: "但", 28: "何", 29: "珥", 30: "摩", 31: "俄", 32: "拿",
    33: "彌", 34: "鴻", 35: "哈", 36: "番", 37: "該", 38: "亞", 39: "瑪",
    40: "太", 41: "可", 42: "路", 43: "約", 44: "徒", 45: "羅", 46: "林前", 47: "林後",
    48: "加", 49: "弗", 50: "腓", 51: "西", 52: "帖前", 53: "帖後", 54: "提前", 55: "提後",
    56: "多", 57: "門", 58: "來", 59: "雅", 60: "彼前", 61: "彼後", 62: "約一", 63: "約二",
    64: "約三", 65: "猶", 66: "啟",
    70: "巴錄", 72: "亞撒利雅禱詞", 73: "彼勒與大龍", 75: "蘇撒拿", 76: "以斯得拉一書",
    77: "以斯得拉一書", 78: "以斯帖補篇", 79: "耶利米書信", 80: "猶滴傳",
    81: "瑪上", 82: "瑪下", 83: "瑪三", 84: "瑪四", 85: "瑪拿西禱詞",
    87: "便西拉智訓", 88: "多比傳", 89: "所羅門智訓", 90: "所羅門詩篇", 91: "頌歌",
}

_CJK_SPACE_RE = re.compile(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])")


def clean_tc_spaces(s: str) -> str:
    return _CJK_SPACE_RE.sub("", (s or "").strip())


def ref_link(b: int, c: int, v: int, is_tc: bool) -> str:
    abbr = BOOK_ABBR_TC.get(b, f"書{b}") if is_tc else BOOK_ABBR_EN.get(b, f"Bk{b}")
    return f'<ref onclick="bcv({b},{c},{v})">{abbr} {c}:{v}</ref>'


def load_wid_map(fname: str) -> dict[int, str]:
    out = {}
    with open(os.path.join(AB_DIR, fname), encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 7:
                out[int(p[0])] = p[6].strip()
    return out


def parse_sense_id(tag: str) -> str:
    tag = (tag or "").strip()
    if not tag or tag in ("Core", "核心詞義"):
        return ""
    if ":" in tag:
        return tag.split(":", 1)[0].strip()
    return ""


def make_agg():
    return {
        "total": 0,
        "concise": Counter(),
        "ctx": defaultdict(lambda: {"cnt": 0, "refs": []}),
        "sense_cnt": Counter(),
        "sense_refs": defaultdict(list),
        "sense_tag_cnt": Counter(),
    }


def record_row(agg, concise: str, sense_tag: str, ctx_sense: str, bcv: tuple, is_tc: bool):
    agg["total"] += 1
    if is_tc:
        c_val = clean_tc_spaces(concise)
        x_val = clean_tc_spaces(ctx_sense)
    else:
        c_val = (concise or "").strip().lower()
        x_val = (ctx_sense or "").strip()

    if c_val:
        agg["concise"][c_val] += 1

    if x_val:
        entry = agg["ctx"][x_val]
        entry["cnt"] += 1
        if len(entry["refs"]) < 3 and bcv not in entry["refs"]:
            entry["refs"].append(bcv)

    sid = parse_sense_id(sense_tag)
    if sid:
        agg["sense_cnt"][sid] += 1
        if len(agg["sense_refs"][sid]) < 2 and bcv not in agg["sense_refs"][sid]:
            agg["sense_refs"][sid].append(bcv)
        agg["sense_tag_cnt"][sense_tag.strip()] += 1


def aggregate_all(ot_map, nt_map, lxx_map):
    t0 = time.time()
    en_ot = defaultdict(make_agg)
    en_nt = defaultdict(make_agg)
    en_lxx = defaultdict(make_agg)
    tc_ot = defaultdict(make_agg)
    tc_nt = defaultdict(make_agg)
    tc_lxx = defaultdict(make_agg)

    # 1. EN OT+NT
    with open(WSD_EN, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 10:
                continue
            b, wid, c, v = int(p[1]), int(p[2]), int(p[3]), int(p[4])
            concise, sense_tag, ctx = p[6], p[8], p[9]
            if b <= 39:
                aid = ot_map.get(wid)
                if aid:
                    record_row(en_ot[aid], concise, sense_tag, ctx, (b, c, v), False)
            else:
                aid = nt_map.get(wid)
                if aid:
                    record_row(en_nt[aid], concise, sense_tag, ctx, (b, c, v), False)

    # 2. EN LXX
    with open(WSD_LXX_EN, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 9:
                continue
            wid, b, c, v = int(p[0]), int(p[1]), int(p[2]), int(p[3])
            aid = lxx_map.get(wid)
            if aid:
                record_row(en_lxx[aid], p[5], p[7], p[8], (b, c, v), False)

    # 3. TC OT+NT
    with open(WSD_TC, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 11:
                continue
            b, wid, c, v = int(p[1]), int(p[2]), int(p[3]), int(p[4])
            concise, sense_tag, ctx = p[7], p[9], p[10]
            if b <= 39:
                aid = ot_map.get(wid)
                if aid:
                    record_row(tc_ot[aid], concise, sense_tag, ctx, (b, c, v), True)
            else:
                aid = nt_map.get(wid)
                if aid:
                    record_row(tc_nt[aid], concise, sense_tag, ctx, (b, c, v), True)

    # 4. TC LXX
    with open(WSD_LXX_TC, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 10:
                continue
            wid, b, c, v = int(p[0]), int(p[1]), int(p[2]), int(p[3])
            aid = lxx_map.get(wid)
            if aid:
                record_row(tc_lxx[aid], p[6], p[8], p[9], (b, c, v), True)

    print(
        f"Aggregated WSD data in {time.time() - t0:.2f}s: "
        f"EN(OT={len(en_ot):,}, NT={len(en_nt):,}, LXX={len(en_lxx):,}) | "
        f"TC(OT={len(tc_ot):,}, NT={len(tc_nt):,}, LXX={len(tc_lxx):,})"
    )
    return en_ot, en_nt, en_lxx, tc_ot, tc_nt, tc_lxx


# ---------------------------------------------------------------------------
# HTML section formatters & surgical upgraders
# ---------------------------------------------------------------------------
_RE_CORE_P_EN = re.compile(r"(<p><b>Core Meaning:</b>.*?</p>)", re.DOTALL)
_RE_CORE_P_TC = re.compile(r"(<p><b>核心詞義：</b>.*?</p>)", re.DOTALL)
_RE_CORPUS_REND_EN = re.compile(r"<br><b>Corpus Renderings:</b>.*?(?=</p>)", re.DOTALL)
_RE_CORPUS_REND_TC = re.compile(r"<br><b>語料譯法：</b>.*?(?=</p>)", re.DOTALL)

_RE_LA_EN = re.compile(r"(<p><b>Lexical Analysis:</b><br>)(.*?)(</p>)", re.DOTALL)
_RE_LA_TC = re.compile(r"(<p><b>詞義分析：</b><br>)(.*?)(</p>)", re.DOTALL)
_RE_OLD_FREQ = re.compile(r'\s*<small class="sense-freq">.*?</small>', re.DOTALL)
_RE_SENSE_MARKER = re.compile(r"<b>([IVX]+|\d+|[a-z])\.?</b>")

_RE_ABT_EN = re.compile(r"<p><b>Accord Bible Contextual Renderings:</b>.*?</p>", re.DOTALL)
_RE_ABT_TC = re.compile(r"<p><b>同心聖經語境譯法：</b>.*?</p>", re.DOTALL)

_RE_BRIDGE_EN = re.compile(r"<p><b>LXX → NT Bridge:</b>.*?</p>", re.DOTALL)
_RE_BRIDGE_TC = re.compile(r"<p><b>七十士譯本 → 新約語義橋接：</b>.*?</p>", re.DOTALL)


def format_corpus_renderings(concise_counter: Counter, is_tc: bool) -> str:
    top = concise_counter.most_common(8)
    if not top:
        return ""
    if is_tc:
        return "、".join(f"<i>{html.escape(g)}</i>（{c:,}×）" for g, c in top)
    return ", ".join(f"<i>{html.escape(g)}</i> ({c:,}×)" for g, c in top)


def update_corpus_renderings(entry_html: str, concise_counter: Counter, is_tc: bool) -> tuple[str, bool]:
    spec = format_corpus_renderings(concise_counter, is_tc)
    if not spec:
        return entry_html, False

    if is_tc:
        m = _RE_CORE_P_TC.search(entry_html)
        if not m:
            return entry_html, False
        block = m.group(1)
        block = _RE_CORPUS_REND_TC.sub("", block)
        new_block = block[:-4] + f"<br><b>語料譯法：</b>{spec}</p>"
        return entry_html[:m.start()] + new_block + entry_html[m.end():], True
    else:
        m = _RE_CORE_P_EN.search(entry_html)
        if not m:
            return entry_html, False
        block = m.group(1)
        if _RE_CORPUS_REND_EN.search(block):
            new_block = _RE_CORPUS_REND_EN.sub(f"<br><b>Corpus Renderings:</b> {spec}", block, count=1)
        else:
            new_block = block[:-4] + f"<br><b>Corpus Renderings:</b> {spec}</p>"
        return entry_html[:m.start()] + new_block + entry_html[m.end():], True


def inject_sense_frequencies(entry_html: str, sense_cnt: Counter, sense_refs: dict, total_occ: int, is_tc: bool) -> tuple[str, int]:
    if not sense_cnt or total_occ <= 0:
        return entry_html, 0
    rx = _RE_LA_TC if is_tc else _RE_LA_EN
    m = rx.search(entry_html)
    if not m:
        return entry_html, 0

    body = _RE_OLD_FREQ.sub("", m.group(2))

    # Precompute rolled-up counts for parent Roman / numeric prefixes
    rollup = Counter()
    for sid, cnt in sense_cnt.items():
        rollup[sid] += cnt
        parts = sid.split(".")
        if len(parts) >= 2:
            rollup[parts[0]] += cnt
        if len(parts) >= 3:
            rollup[".".join(parts[:2])] += cnt

    cur_roman = ""
    cur_num = ""
    injected = 0

    def repl(mm):
        nonlocal cur_roman, cur_num, injected
        tok = mm.group(1)
        full = mm.group(0)
        # Check if this marker sits at start of segment or after <br> / &nbsp; / whitespace
        start = mm.start()
        prefix_ctx = body[max(0, start - 20):start]
        if start > 0 and not re.search(r"(?:<br\s*/?>|&nbsp;|\s)$", prefix_ctx):
            return full

        if re.fullmatch(r"[IVX]+", tok):
            cur_roman = tok
            cur_num = ""
            sid = cur_roman
            # Skip "Syntax:" / "句法：" header
            after = body[mm.end():mm.end() + 20].lstrip()
            if after.lower().startswith("syntax:") or after.startswith("句法："):
                return full
        elif tok.isdigit():
            cur_num = tok
            sid = f"{cur_roman}.{cur_num}" if cur_roman else cur_num
        elif re.fullmatch(r"[a-z]", tok) and (cur_num or cur_roman):
            base = f"{cur_roman}.{cur_num}" if (cur_roman and cur_num) else (cur_num or cur_roman)
            sid = f"{base}.{tok}"
        else:
            return full

        direct_cnt = sense_cnt.get(sid, 0)
        cnt = direct_cnt if direct_cnt > 0 else rollup.get(sid, 0)
        if cnt <= 0:
            return full

        pct = (cnt / total_occ) * 100.0
        pct_s = f"{pct:.1f}%" if pct < 99.95 else "100%"
        refs = sense_refs.get(sid, []) if direct_cnt > 0 else []
        injected += 1
        if is_tc:
            if refs:
                r_s = "、".join(ref_link(b, c, v, True) for b, c, v in refs[:2])
                badge = f' <small class="sense-freq">[{cnt:,}×，{pct_s}；{r_s}]</small>'
            else:
                badge = f' <small class="sense-freq">[{cnt:,}×，{pct_s}]</small>'
        else:
            if refs:
                r_s = ", ".join(ref_link(b, c, v, False) for b, c, v in refs[:2])
                badge = f' <small class="sense-freq">[{cnt:,}×, {pct_s}; {r_s}]</small>'
            else:
                badge = f' <small class="sense-freq">[{cnt:,}×, {pct_s}]</small>'
        return full + badge

    new_body = _RE_SENSE_MARKER.sub(repl, body)
    if injected == 0:
        return entry_html, 0
    return entry_html[:m.start()] + m.group(1) + new_body + m.group(3) + entry_html[m.end():], injected


def render_ctx_line(label: str, ctx_dict: dict, is_tc: bool) -> str:
    if not ctx_dict:
        return ""
    ranked = sorted(ctx_dict.items(), key=lambda kv: (-kv[1]["cnt"], kv[0]))[:8]
    chunks = []
    for phrase, info in ranked:
        if is_tc:
            refs = "、".join(ref_link(b, c, v, True) for b, c, v in info["refs"][:3])
            chunks.append(f"<i>{html.escape(phrase)}</i>（{info['cnt']:,}×；{refs}）")
        else:
            refs = ", ".join(ref_link(b, c, v, False) for b, c, v in info["refs"][:3])
            chunks.append(f"<i>{html.escape(phrase)}</i> ({info['cnt']:,}×; {refs})")
    return f"<b>{label}</b>" + (" " if not is_tc else "") + " · ".join(chunks)


def update_contextual_renderings(entry_html: str, lines: list[str], is_tc: bool) -> tuple[str, bool]:
    valid = [ln for ln in lines if ln]
    if not valid:
        return entry_html, False
    if is_tc:
        block = "<p><b>同心聖經語境譯法：</b><br>" + "<br>".join(valid) + "</p>"
        if _RE_ABT_TC.search(entry_html):
            return _RE_ABT_TC.sub(lambda _: block, entry_html, count=1), True
        # Insert after 詞義分析 if absent
        m = _RE_LA_TC.search(entry_html)
        if m:
            return entry_html[:m.end()] + block + entry_html[m.end():], True
        return entry_html, False
    else:
        block = "<p><b>Accord Bible Contextual Renderings:</b><br>" + "<br>".join(valid) + "</p>"
        if _RE_ABT_EN.search(entry_html):
            return _RE_ABT_EN.sub(lambda _: block, entry_html, count=1), True
        m = _RE_LA_EN.search(entry_html)
        if m:
            return entry_html[:m.end()] + block + entry_html[m.end():], True
        return entry_html, False


def build_bridge_block(lxx_agg: dict, nt_agg: dict, is_tc: bool) -> str:
    lxx_c, nt_c = lxx_agg["total"], nt_agg["total"]
    if lxx_c <= 0 or nt_c <= 0:
        return ""

    top_lxx_g = [g for g, _ in lxx_agg["concise"].most_common(3)]
    top_nt_g = [g for g, _ in nt_agg["concise"].most_common(3)]

    lxx_top_tag = lxx_agg["sense_tag_cnt"].most_common(1)[0] if lxx_agg["sense_tag_cnt"] else None
    nt_top_tag = nt_agg["sense_tag_cnt"].most_common(1)[0] if nt_agg["sense_tag_cnt"] else None

    if is_tc:
        lg_s = "、".join(f"<i>{html.escape(g)}</i>" for g in top_lxx_g) or "—"
        ng_s = "、".join(f"<i>{html.escape(g)}</i>" for g in top_nt_g) or "—"
        ls_part = ""
        if lxx_top_tag:
            lp = (lxx_top_tag[1] / lxx_c) * 100.0
            ls_part = f"（主要義項：<i>{html.escape(lxx_top_tag[0])}</i>，{lp:.0f}%）"
        ns_part = ""
        if nt_top_tag:
            np_ = (nt_top_tag[1] / nt_c) * 100.0
            ns_part = f"（主要義項：<i>{html.escape(nt_top_tag[0])}</i>，{np_:.0f}%）"
        return (
            f"<p><b>七十士譯本 → 新約語義橋接：</b>"
            f"橫跨兩大語料（七十士譯本 {lxx_c:,}× → 新約 {nt_c:,}×）。"
            f"七十士譯本主要語境詞義：{lg_s}{ls_part} → 新約主要語境詞義：{ng_s}{ns_part}。</p>"
        )
    else:
        lg_s = ", ".join(f"<i>{html.escape(g)}</i>" for g in top_lxx_g) or "—"
        ng_s = ", ".join(f"<i>{html.escape(g)}</i>" for g in top_nt_g) or "—"
        ls_part = ""
        if lxx_top_tag:
            lp = (lxx_top_tag[1] / lxx_c) * 100.0
            ls_part = f" (top sense: <i>{html.escape(lxx_top_tag[0])}</i>, {lp:.0f}%)"
        ns_part = ""
        if nt_top_tag:
            np_ = (nt_top_tag[1] / nt_c) * 100.0
            ns_part = f" (top sense: <i>{html.escape(nt_top_tag[0])}</i>, {np_:.0f}%)"
        return (
            f"<p><b>LXX → NT Bridge:</b> "
            f"Spanning both corpora (LXX {lxx_c:,}× → NT {nt_c:,}×). "
            f"Dominant LXX glosses: {lg_s}{ls_part} → dominant NT glosses: {ng_s}{ns_part}.</p>"
        )


def update_bridge(entry_html: str, lxx_agg: dict, nt_agg: dict, is_tc: bool) -> tuple[str, bool]:
    blk = build_bridge_block(lxx_agg, nt_agg, is_tc)
    if not blk:
        return entry_html, False
    rx = _RE_BRIDGE_TC if is_tc else _RE_BRIDGE_EN
    if rx.search(entry_html):
        return rx.sub(lambda _: blk, entry_html, count=1), True
    return entry_html, False


# ---------------------------------------------------------------------------
# TSV updater + SQLite .lexicon compiler
# ---------------------------------------------------------------------------
def upgrade_tsv(fname: str, is_abhl: bool, is_tc: bool, ot_d, nt_d, lxx_d):
    t0 = time.time()
    path = os.path.join(AB_DIR, fname)
    tmp = path + ".tmp"
    stats = Counter()

    with open(path, encoding="utf-8") as fin, open(tmp, "w", encoding="utf-8") as fout:
        hdr = fin.readline()
        fout.write(hdr)
        for line in fin:
            p = line.rstrip("\n").split("\t")
            if len(p) < 4:
                fout.write(line)
                continue
            aid = p[0].strip()
            h = p[3]
            stats["entries"] += 1

            if is_abhl:
                agg = ot_d.get(aid)
                if agg:
                    h, ok1 = update_corpus_renderings(h, agg["concise"], is_tc)
                    if ok1:
                        stats["corpus_rend"] += 1
                    h, n2 = inject_sense_frequencies(h, agg["sense_cnt"], agg["sense_refs"], agg["total"], is_tc)
                    if n2:
                        stats["sense_freq_entries"] += 1
                        stats["sense_freq_badges"] += n2
                    lbl = "舊約（ABT-TC）：" if is_tc else "OT (ABT):"
                    h, ok3 = update_contextual_renderings(h, [render_ctx_line(lbl, agg["ctx"], is_tc)], is_tc)
                    if ok3:
                        stats["ctx_rend"] += 1
            else:
                a_nt = nt_d.get(aid)
                a_lxx = lxx_d.get(aid)
                comb_concise = Counter()
                comb_sense_cnt = Counter()
                comb_sense_refs = defaultdict(list)
                comb_total = 0
                for sub in (a_lxx, a_nt):
                    if sub:
                        comb_total += sub["total"]
                        comb_concise.update(sub["concise"])
                        comb_sense_cnt.update(sub["sense_cnt"])
                        for sid, rlist in sub["sense_refs"].items():
                            for r in rlist:
                                if len(comb_sense_refs[sid]) < 2 and r not in comb_sense_refs[sid]:
                                    comb_sense_refs[sid].append(r)

                if comb_total > 0:
                    h, ok1 = update_corpus_renderings(h, comb_concise, is_tc)
                    if ok1:
                        stats["corpus_rend"] += 1
                    h, n2 = inject_sense_frequencies(h, comb_sense_cnt, comb_sense_refs, comb_total, is_tc)
                    if n2:
                        stats["sense_freq_entries"] += 1
                        stats["sense_freq_badges"] += n2

                    lines = []
                    if a_lxx:
                        lbl = "同心聖經七十士譯本：" if is_tc else "LXX (Accord LXX):"
                        lines.append(render_ctx_line(lbl, a_lxx["ctx"], is_tc))
                    if a_nt:
                        lbl = "新約（ABT-TC）：" if is_tc else "NT (ABT):"
                        lines.append(render_ctx_line(lbl, a_nt["ctx"], is_tc))
                    h, ok3 = update_contextual_renderings(h, lines, is_tc)
                    if ok3:
                        stats["ctx_rend"] += 1

                if a_lxx and a_nt:
                    h, ok4 = update_bridge(h, a_lxx, a_nt, is_tc)
                    if ok4:
                        stats["bridge"] += 1

            assert "\t" not in h and "\n" not in h, f"{fname} {aid}: stray tab/newline"
            p[3] = h
            fout.write("\t".join(p) + "\n")

    os.replace(tmp, path)
    print(f"Upgraded {fname} in {time.time() - t0:.2f}s: {dict(stats)}")


_LEADING_ZERO_RE = re.compile(r"^([HG])0+(\d+)")


def normalize_strong(code: str) -> str:
    return _LEADING_ZERO_RE.sub(r"\1\2", code.strip())


def compile_lexicon(tsv_path: str, db_name: str, info_title: str):
    t0 = time.time()
    out1 = os.path.join(LEX_DIR, db_name)
    out2 = os.path.join(BM_LEX_DIR, db_name)
    tmp = out1 + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)

    records = [("info", info_title)]
    seen = {"info"}
    estrong_map = defaultdict(list)
    primary_count = 0

    with open(tsv_path, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\r\n").split("\t")
            if len(p) < 4:
                continue
            eid, es_col, content = p[0].strip(), p[1].strip(), p[3].strip()
            if eid and eid not in seen:
                records.append((eid, content))
                seen.add(eid)
                primary_count += 1
            if es_col:
                for tok in re.split(r"[,;\s]+", es_col):
                    es = normalize_strong(tok)
                    if es:
                        estrong_map[es].append(content)

    estrong_count = 0
    for es, contents in sorted(estrong_map.items()):
        if es not in seen:
            combined = contents[0] if len(contents) == 1 else "<br><hr><br>".join(dict.fromkeys(contents))
            records.append((es, combined))
            seen.add(es)
            estrong_count += 1

    os.makedirs(LEX_DIR, exist_ok=True)
    conn = sqlite3.connect(tmp)
    cur = conn.cursor()
    cur.execute("CREATE TABLE Lexicon (Topic NVARCHAR(100), Definition TEXT)")
    cur.executemany("INSERT INTO Lexicon (Topic, Definition) VALUES (?, ?)", records)
    cur.execute("CREATE INDEX idx_topic ON Lexicon (Topic)")
    conn.commit()
    conn.close()
    os.replace(tmp, out1)

    if os.path.isdir(BM_LEX_DIR):
        shutil.copy2(out1, out2)

    sz = os.path.getsize(out1) / (1024 * 1024)
    print(
        f"Compiled {db_name} ({sz:.2f} MB) in {time.time() - t0:.2f}s: "
        f"{len(records):,} rows (1 info + {primary_count:,} primary + {estrong_count:,} eStrong)"
    )


def main():
    ot_map = load_wid_map("mapping_ABHL.tsv")
    nt_map = load_wid_map("mapping_ABGL.tsv")
    lxx_map = load_wid_map("mapping_ABGL_LXX.tsv")
    print(f"Loaded maps: OT={len(ot_map):,}, NT={len(nt_map):,}, LXX={len(lxx_map):,}")

    en_ot, en_nt, en_lxx, tc_ot, tc_nt, tc_lxx = aggregate_all(ot_map, nt_map, lxx_map)

    # Upgrade EN & TC TSVs
    upgrade_tsv("ABHL.tsv", True, False, en_ot, en_nt, en_lxx)
    upgrade_tsv("ABGL.tsv", False, False, en_ot, en_nt, en_lxx)
    upgrade_tsv("ABHL-TC.tsv", True, True, tc_ot, tc_nt, tc_lxx)
    upgrade_tsv("ABGL-TC.tsv", False, True, tc_ot, tc_nt, tc_lxx)

    # Compile EN & TC .lexicon SQLite DBs
    compile_lexicon(os.path.join(AB_DIR, "ABHL.tsv"), "ABHL.lexicon", "AccordBible Hebrew Lexicon")
    compile_lexicon(os.path.join(AB_DIR, "ABGL.tsv"), "ABGL.lexicon", "AccordBible Greek Lexicon")
    compile_lexicon(os.path.join(AB_DIR, "ABHL-TC.tsv"), "ABHL-TC.lexicon", "同心聖經希伯來文詞典（繁體中文版）")
    compile_lexicon(os.path.join(AB_DIR, "ABGL-TC.tsv"), "ABGL-TC.lexicon", "同心聖經希臘文詞典（繁體中文版）")

    # Sync SC TSVs + compile ABHL-SC.lexicon & ABGL-SC.lexicon
    sc_script = os.path.join(REPO_ROOT, "scripts", "build_abhl_abgl_sc.py")
    print("Running build_abhl_abgl_sc.py to sync SC editions & compile SC .lexicon DBs...")
    subprocess.run([sys.executable, sc_script], check=True)
    print("All 6 editions upgraded and compiled successfully.")


if __name__ == "__main__":
    main()
