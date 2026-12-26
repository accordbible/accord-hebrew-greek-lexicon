#!/usr/bin/env python3
"""
Build Traditional Chinese editions of AccordBible Hebrew & Greek Lexicons:
  - lexicons/ABHL_ABGL/ABHL-TC.tsv  -> ABHL-TC.lexicon
  - lexicons/ABHL_ABGL/ABGL-TC.tsv  -> ABGL-TC.lexicon

Hybrid architecture:
  1. Deterministic Traditional Chinese data-driven skeleton localized from
     v1.4 ABHL.tsv / ABGL.tsv with bilingual scholarly Hebrew/Aramaic stem
     labels (e.g. Qal（基本幹）, Hiphil（使役幹）), standardized TC Greek
     grammatical terminology, TC Bible book abbreviations, and TC Onomastic labels.
  2. True Traditional Chinese contextual renderings computed directly from
     morphology_tc.tsv (overlaid with morphology_tc_corrected.tsv) and
     morphologyLXX.sqlite TranslationChinese (overlaid with morphologyLXX_tc_corrected.tsv).
  3. Anchored Traditional Chinese Core Meaning & Lexical Analysis authored
     via model="pro" (Top 450 core lemmas) and model="flash" (remaining 23,400).
  4. Compiles byte-identical ABHL-TC.lexicon & ABGL-TC.lexicon into both
     lexicons/lexicons/ and /home/eliran/biblemate/data/lexicons/.
"""
import csv
import html as html_lib
import json
import os
import re
import shutil
import sqlite3
import sys
import time
from collections import defaultdict

csv.field_size_limit(sys.maxsize)

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AB_DIR = os.path.join(REPO_ROOT, "lexicons", "ABHL_ABGL")
LEX_DIR = os.path.join(REPO_ROOT, "lexicons", "lexicons")
BM_LEX_DIR = "/home/eliran/biblemate/data/lexicons"
SCRATCH = "/home/eliran/.gemini/antigravity/brain/280e1f7d-ed9a-4ab3-adaa-bd38f4924dbc/scratch"

MORPH_TC = "/home/eliran/dev/LXX-Rahlfs-1935/29_Traditional_Chinese_Translation_HebrewOT_GreekNT_Gemini/outputs/morphology_tc.tsv"
LXX_DB = "/home/eliran/biblemate/data/morphologyLXX.sqlite"
CORR_TC_OTNT = os.path.join(AB_DIR, "morphology_tc_corrected.tsv")
CORR_TC_LXX = os.path.join(AB_DIR, "morphologyLXX_tc_corrected.tsv")

# Standard Traditional Chinese Bible book abbreviations (OT 1-39, NT 40-66, LXX Deuterocanonical 70-91)
BOOK_TC = {
    1: "創", 2: "出", 3: "利", 4: "民", 5: "申", 6: "書", 7: "士", 8: "得",
    9: "撒上", 10: "撒下", 11: "王上", 12: "王下", 13: "代上", 14: "代下", 15: "拉", 16: "尼",
    17: "斯", 18: "伯", 19: "詩", 20: "箴", 21: "傳", 22: "歌", 23: "賽", 24: "耶",
    25: "哀", 26: "結", 27: "但", 28: "何", 29: "珥", 30: "摩", 31: "俄", 32: "拿",
    33: "彌", 34: "鴻", 35: "哈", 36: "番", 37: "該", 38: "亞", 39: "瑪",
    40: "太", 41: "可", 42: "路", 43: "約", 44: "徒", 45: "羅", 46: "林前", 47: "林後",
    48: "加", 49: "弗", 50: "腓", 51: "西", 52: "帖前", 53: "帖後", 54: "提前", 55: "提後",
    56: "多", 57: "門", 58: "來", 59: "雅", 60: "彼前", 61: "彼後", 62: "約壹", 63: "約貳",
    64: "約參", 65: "猶", 66: "啟",
    70: "巴", 72: "亞撒利雅禱詞", 73: "彼勒與大龍", 75: "蘇撒拿", 76: "厄上", 77: "厄上",
    78: "斯補", 79: "耶書", 80: "友", 81: "瑪上", 82: "瑪下", 83: "瑪三", 84: "瑪四",
    85: "瑪禱", 87: "德", 88: "多比", 89: "智", 90: "所羅門詩篇", 91: "頌歌",
}

EN_BOOK_TO_TC = {
    "Gen": "創", "Exod": "出", "Lev": "利", "Num": "民", "Deut": "申", "Josh": "書", "Judg": "士", "Ruth": "得",
    "1Sam": "撒上", "2Sam": "撒下", "1Kgs": "王上", "2Kgs": "王下", "1Chr": "代上", "2Chr": "代下", "Ezra": "拉", "Neh": "尼",
    "Esth": "斯", "Job": "伯", "Ps": "詩", "Prov": "箴", "Eccl": "傳", "Song": "歌", "Isa": "賽", "Jer": "耶",
    "Lam": "哀", "Ezek": "結", "Dan": "但", "Hos": "何", "Joel": "珥", "Amos": "摩", "Obad": "俄", "Jonah": "拿",
    "Mic": "彌", "Nah": "鴻", "Hab": "哈", "Zeph": "番", "Hag": "該", "Zech": "亞", "Mal": "瑪",
    "Matt": "太", "Mark": "可", "Luke": "路", "John": "約", "Acts": "徒", "Rom": "羅", "1Cor": "林前", "2Cor": "林後",
    "Gal": "加", "Eph": "弗", "Phil": "腓", "Col": "西", "1Thess": "帖前", "2Thess": "帖後", "1Tim": "提前", "2Tim": "提後",
    "Titus": "多", "Phlm": "門", "Heb": "來", "Jas": "雅", "1Pet": "彼前", "2Pet": "彼後", "1John": "約壹", "2John": "約貳",
    "3John": "約參", "Jude": "猶", "Rev": "啟",
    "Bar": "巴", "PrAzar": "亞撒利雅禱詞", "Bel": "彼勒與大龍", "Sus": "蘇撒拿", "1Esdr": "厄上",
    "AddEsth": "斯補", "EpJer": "耶書", "Jdt": "友", "1Macc": "瑪上", "2Macc": "瑪下", "3Macc": "瑪三", "4Macc": "瑪四",
    "PrMan": "瑪禱", "Sir": "德", "Tob": "多比", "Wis": "智", "PsSol": "所羅門詩篇", "Od": "頌歌",
}

# Bilingual scholarly Hebrew/Aramaic Binyan labels
HEB_STEM_MAP = {
    "Qal": "Qal（基本幹）",
    "Niphal": "Niphal（被動／反身幹）",
    "Piel": "Piel（加強幹）",
    "Pual": "Pual（加強被動幹）",
    "Hiphil": "Hiphil（使役幹）",
    "Hophal": "Hophal（使役被動幹）",
    "Hithpael": "Hithpael（反身幹）",
    "Polel": "Polel（重疊加強幹）",
    "Polal": "Polal（重疊被動幹）",
    "Hithpolel": "Hithpolel（重疊反身幹）",
    "Poel": "Poel（長音加強幹）",
    "Poal": "Poal（長音被動幹）",
    "Pilpel": "Pilpel（疊音加強幹）",
    "Polpal": "Polpal（疊音被動幹）",
    "Hithpalpel": "Hithpalpel（疊音反身幹）",
    "Hishtaphel": "Hishtaphel（反身使役幹）",
    "Nithpael": "Nithpael（被動反身幹）",
    "Hotpaal": "Hotpaal（被動反身幹）",
    "Hothpaal": "Hothpaal（被動反身幹）",
    "Peal": "Peal（亞蘭文基本幹）",
    "Peil": "Peil（亞蘭文被動幹）",
    "Pael": "Pael（亞蘭文加強幹）",
    "Haphel": "Haphel（亞蘭文使役幹）",
    "Aphel": "Aphel（亞蘭文使役幹）",
    "Hophal (Aram)": "Hophal（亞蘭文使役被動幹）",
    "Hithpeel": "Hithpeel（亞蘭文基本反身幹）",
    "Hithpaal": "Hithpaal（亞蘭文加強反身幹）",
    "Shaphel": "Shaphel（亞蘭文使役幹）",
    "Hishtaphal": "Hishtaphal（亞蘭文反身使役幹）",
    "Ithpeel": "Ithpeel（亞蘭文被動幹）",
    "Ithpaal": "Ithpaal（亞蘭文反身幹）",
}

HEB_MORPH_MAP = {
    "Absolute Singular": "絕對態單數",
    "Absolute Plural": "絕對態複數",
    "Absolute Dual": "絕對態雙數",
    "Construct Singular": "附屬態單數",
    "Construct Plural": "附屬態複數",
    "Construct Dual": "附屬態雙數",
    "With Pronominal Suffix Singular": "帶人稱字尾單數",
    "With Pronominal Suffix Plural": "帶人稱字尾複數",
    "With Pronominal Suffix Dual": "帶人稱字尾雙數",
    "Perfect (Qatal)": "完成式（Qatal）",
    "Imperfect (Yiqtol)": "未完成式（Yiqtol）",
    "Wayyiqtol (Narrative)": "敘事過去式（Wayyiqtol）",
    "Imperative": "祈使式",
    "Infinitive Construct": "附屬不定詞",
    "Infinitive Absolute": "絕對不定詞",
    "Active Participle": "主動分詞",
    "Passive Participle": "被動分詞",
    "Substantivized Active Participle": "名詞化主動分詞",
    "Substantivized Passive Participle": "名詞化被動分詞",
}

GRK_TOKEN_MAP = {
    "Nominative": "主格", "Genitive": "屬格", "Dative": "與格", "Accusative": "受格", "Vocative": "呼格",
    "Singular": "單數", "Plural": "複數", "Dual": "雙數",
    "Present": "現在式", "Imperfect": "未完成式", "Future": "未來式", "Aorist": "不定過去式",
    "Perfect": "完成式", "Pluperfect": "過去完成式",
    "Active": "主動", "Middle": "關身", "Passive": "被動", "Middle/Passive": "關身／被動", "Deponent": "異態",
    "Mid/PassDep": "關身／被動異態", "Mid/Pass": "關身／被動", "MidDep": "關身異態", "PassDep": "被動異態", "Pass": "被動", "Mid": "關身",
    "Indicative": "直說語氣", "Subjunctive": "假設語氣", "Optative": "祈願語氣", "Imperative": "祈使語氣",
    "Infinitive": "不定詞", "Participle": "分詞",
    "Masculine": "陽性", "Feminine": "陰性", "Neuter": "中性",
    "Comparative": "比較級", "Superlative": "最高級", "Indeclinable": "無詞形變化",
}

POS_MAP = [
    ("Proper Noun", "專有名詞"),
    ("Personal Pronoun", "人稱代名詞"),
    ("Demonstrative Pronoun", "指示代名詞"),
    ("Interrogative Pronoun", "疑問代名詞"),
    ("Relative Pronoun", "關係代名詞"),
    ("Reflexive Pronoun", "反身代名詞"),
    ("Indefinite Pronoun", "不定代名詞"),
    ("Possessive Pronoun", "所有格代名詞"),
    ("Reciprocal Pronoun", "相互代名詞"),
    ("Correlative Pronoun", "關聯代名詞"),
    ("Pronoun", "代名詞"),
    ("Preposition", "介系詞"),
    ("Conjunction", "連接詞"),
    ("Interjection", "感嘆詞"),
    ("Particle", "語氣詞"),
    ("Article", "冠詞"),
    ("Adjective", "形容詞"),
    ("Adverb", "副詞"),
    ("Numeral", "數詞"),
    ("Noun", "名詞"),
    ("Verb", "動詞"),
]

GENRE_MAP = [
    ("Historical Books", "歷史書"),
    ("Poetry & Wisdom", "詩歌與智慧書"),
    ("Poetry &amp; Wisdom", "詩歌與智慧書"),
    ("Major Prophets", "大先知書"),
    ("Minor Prophets", "小先知書"),
    ("Deuterocanonical", "次經"),
    ("Pauline Epistles", "保羅書信"),
    ("General Epistles", "大公書信"),
    ("Pentateuch", "摩西五經"),
    ("Prophets", "先知書"),
    ("Gospels", "福音書"),
    ("Revelation", "啟示錄"),
    ("Acts", "使徒行傳"),
]

RE_PUNCT_ONLY = re.compile(r"^[\s、，。；：！？「」『』（）—–\-‧·….,;:!?\"'“”‘’()\[\]]+$")
RE_REF = re.compile(r'(<ref onclick="bcv\((\d+),(\d+),(\d+)\)">)([^<]+)(</ref>)')
RE_CORE_BLOCK = re.compile(r"<p><b>Core Meaning:</b>.*?</p>", re.DOTALL)
RE_LA_BLOCK = re.compile(r"<p><b>Lexical Analysis:</b><br>.*?</p>", re.DOTALL)
RE_ABT_BLOCK = re.compile(r"<p><b>Accord Bible Contextual Renderings:</b>.*?</p>", re.DOTALL)
RE_BRIDGE_BLOCK = re.compile(r"<p><b>LXX → NT Bridge:</b>.*?</p>", re.DOTALL)


def bcv_tc(b: int, c: int, v: int) -> str:
    return f'<ref onclick="bcv({b},{c},{v})">{BOOK_TC.get(b, f"書{b}")} {c}:{v}</ref>'


def translate_grk_morph_label(label: str) -> str:
    parts = label.split()
    out = []
    for p in parts:
        out.append(GRK_TOKEN_MAP.get(p, p))
    return "".join(out)


def localize_refs_and_books(html: str) -> str:
    # 1. Replace <ref onclick="bcv(b,c,v)">Book c:v</ref> with TC book abbr
    html = RE_REF.sub(lambda m: f"{m.group(1)}{BOOK_TC.get(int(m.group(2)), m.group(5).split()[0])} {m.group(3)}:{m.group(4)}{m.group(6)}", html)
    # 2. Replace Primary Books / Canonical Distribution book abbreviations like "Gen (504)" -> "創 (504)"
    def repl_book_cnt(m):
        bk = m.group(1)
        if bk in EN_BOOK_TO_TC:
            return f"{EN_BOOK_TO_TC[bk]} ({m.group(2)})"
        return m.group(0)
    html = re.sub(r"\b([1-4]?[A-Za-z]{2,7})\s+\(([0-9,]+)\)", repl_book_cnt, html)
    return html


def localize_header(hdr_p: str, is_abhl: bool) -> str:
    s = hdr_p
    s = s.replace("<b>Biblical Hebrew</b>", "<b>聖經希伯來文</b>")
    s = s.replace("<b>Biblical Aramaic</b>", "<b>聖經亞蘭文</b>")
    s = s.replace("<b>NT &amp; LXX</b>", "<b>新約與七十士譯本</b>")
    s = s.replace("<b>LXX only</b>", "<b>僅見於七十士譯本</b>")
    s = s.replace("<b>NT only</b>", "<b>僅見於新約</b>")
    for en_pos, tc_pos in POS_MAP:
        s = re.sub(rf"\b{re.escape(en_pos)}\b", tc_pos, s)
    s = re.sub(r"across (\d+) OT books?", r"見於 \1 卷舊約書卷", s)
    s = re.sub(r"NT:\s*([0-9,]+×)\s*in\s*(\d+)\s*books?", r"新約：\1（\2 卷）", s)
    s = re.sub(r"LXX:\s*([0-9,]+×)\s*in\s*(\d+)\s*books?", r"七十士譯本：\1（\2 卷）", s)
    s = re.sub(r"\(([0-9,]+×)\s*in\s*(\d+)\s*LXX books?\)", r"（\1，見於 \2 卷七十士譯本書卷）", s)
    s = re.sub(r"\(([0-9,]+×)\s*in\s*(\d+)\s*NT books?\)", r"（\1，見於 \2 卷新約書卷）", s)
    return s


def localize_onomastic(block: str) -> str:
    s = block
    s = s.replace("<b>Onomastic Profile (v1.1):</b>", "<b>專有名詞考證檔案：</b>")
    s = s.replace("<b>Standard Name:</b>", "<b>標準譯名：</b>")
    s = s.replace("<b>Curated Name Meaning:</b>", "<b>名字涵義：</b>")
    s = s.replace("<b>Aliases / Renamings:</b>", "<b>別名／改名：</b>")
    s = s.replace("<b>Contextual Name Variants:</b>", "<b>語境譯名變體：</b>")
    s = s.replace("<b>Hebrew Source:</b>", "<b>希伯來文原名：</b>")
    s = s.replace("First occurrence:", "首見經文：")
    s = s.replace("confidence:", "可信度：")
    for k, v in [
        ("person", "人物"), ("location", "地名"), ("group", "族群"), ("deity", "神祇"),
        ("month", "月份"), ("festival", "節期"), ("other", "其他"),
        ("high", "高"), ("medium", "中"), ("low", "低"),
    ]:
        s = re.sub(rf"\b{k}\b", v, s)
    return s


def localize_provenance(block: str) -> str:
    if "Single-attestation OT hapax legomenon" in block:
        return "<p><small><b>考證附註：</b>舊約單次出現詞（hapax legomenon，1×）；有關比較閃語詞源與文本校勘討論，請參閱下方連結之 HALOT、BDBE 或 CHALOT 詞條。</small></p>"
    if "Rare LXX-only form/transliteration" in block:
        return "<p><small><b>考證附註：</b>僅見於七十士譯本之罕見詞形／音譯詞（1×，無標準史特朗編號）；請對照七十士譯本經文語境及下方連結之 LSJ 詞條查考。</small></p>"
    if "LXX-only vocabulary/transliteration" in block:
        return "<p><small><b>考證附註：</b>僅見於七十士譯本之詞彙／音譯詞（無標準史特朗編號）；請對照七十士譯本上下文及下方連結之 LSJ 詞條查考。</small></p>"
    if "Single-attestation biblical Greek hapax legomenon" in block:
        return "<p><small><b>考證附註：</b>聖經希臘文單次出現詞（hapax legomenon，1×）；有關文本校勘與古典希臘文平行用例，請參閱下方連結之 BDAG 或 LSJ 詞條。</small></p>"
    return block.replace("<b>Provenance Note:</b>", "<b>考證附註：</b>")


def load_wid_map(fname: str) -> dict[int, str]:
    out = {}
    with open(os.path.join(AB_DIR, fname), encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 7:
                out[int(p[0])] = p[6].strip()
    return out


def render_tc_abt_line(label: str, sense_dict: dict) -> str:
    if not sense_dict:
        return ""
    ranked = sorted(sense_dict.items(), key=lambda x: (-x[1]["cnt"], x[0]))[:8]
    items = []
    for phrase, info in ranked:
        refs = "、".join(bcv_tc(b, c, v) for b, c, v in info["refs"][:2])
        items.append(f"<i>{html_lib.escape(phrase)}</i>（{info['cnt']}×；{refs}）")
    return f"<b>{label}：</b>" + " · ".join(items)


def aggregate_tc_renderings():
    ot_map = load_wid_map("mapping_ABHL.tsv")
    nt_map = load_wid_map("mapping_ABGL.tsv")
    lxx_map = load_wid_map("mapping_ABGL_LXX.tsv")

    otnt_corr = {}
    if os.path.exists(CORR_TC_OTNT):
        with open(CORR_TC_OTNT, encoding="utf-8", newline="") as f:
            r = csv.reader(f, delimiter="\t")
            next(r, None)
            for row in r:
                if len(row) >= 12 and row[-1].strip():
                    otnt_corr[row[0].strip()] = row[-1].strip()
    lxx_corr = {}
    if os.path.exists(CORR_TC_LXX):
        with open(CORR_TC_LXX, encoding="utf-8", newline="") as f:
            r = csv.reader(f, delimiter="\t")
            next(r, None)
            for row in r:
                if len(row) >= 12 and row[-1].strip():
                    lxx_corr[int(row[0].strip())] = row[-1].strip()
    print(f"Loaded TC overrides: OT+NT={len(otnt_corr)}, LXX={len(lxx_corr)}")

    abhl_senses = defaultdict(lambda: defaultdict(lambda: {"cnt": 0, "refs": []}))
    abgl_nt_senses = defaultdict(lambda: defaultdict(lambda: {"cnt": 0, "refs": []}))
    abgl_lxx_senses = defaultdict(lambda: defaultdict(lambda: {"cnt": 0, "refs": []}))

    with open(MORPH_TC, encoding="utf-8", newline="") as f:
        r = csv.reader(f, delimiter="\t")
        next(r)
        for row in r:
            if len(row) < 6:
                continue
            gid = row[0].strip()
            b, wid, c, v = int(row[1]), int(row[2]), int(row[3]), int(row[4])
            tr = otnt_corr.get(gid, row[5].strip())
            if not tr or RE_PUNCT_ONLY.match(tr):
                continue
            if b <= 39:
                aid = ot_map.get(wid)
                if aid:
                    slot = abhl_senses[aid][tr]
                    slot["cnt"] += 1
                    if len(slot["refs"]) < 2 and (not slot["refs"] or slot["refs"][-1] != (b, c, v)):
                        slot["refs"].append((b, c, v))
            else:
                aid = nt_map.get(wid)
                if aid:
                    slot = abgl_nt_senses[aid][tr]
                    slot["cnt"] += 1
                    if len(slot["refs"]) < 2 and (not slot["refs"] or slot["refs"][-1] != (b, c, v)):
                        slot["refs"].append((b, c, v))

    lconn = sqlite3.connect(f"file:{LXX_DB}?mode=ro", uri=True)
    for wid, b, c, v, tr in lconn.execute("SELECT WordID, Book, Chapter, Verse, TranslationChinese FROM morphology WHERE TranslationChinese IS NOT NULL AND TRIM(TranslationChinese) != ''"):
        tr_s = lxx_corr.get(wid, (tr or "").strip())
        if not tr_s or RE_PUNCT_ONLY.match(tr_s):
            continue
        aid = lxx_map.get(wid)
        if aid:
            slot = abgl_lxx_senses[aid][tr_s]
            slot["cnt"] += 1
            if len(slot["refs"]) < 2 and (not slot["refs"] or slot["refs"][-1] != (b, c, v)):
                slot["refs"].append((b, c, v))
    lconn.close()

    print(f"TC renderings aggregated: ABHL={len(abhl_senses):,}, ABGL_NT={len(abgl_nt_senses):,}, ABGL_LXX={len(abgl_lxx_senses):,}")
    return abhl_senses, abgl_nt_senses, abgl_lxx_senses


def load_tc_prose() -> dict[str, dict]:
    prose = {}
    for fn in ["tc_top450_authored.jsonl", "tc_abhl_rest_authored.jsonl", "tc_abgl_rest_authored.jsonl"]:
        p = os.path.join(SCRATCH, fn)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        obj = json.loads(line)
                        prose[obj["id"]] = obj
    print(f"Loaded {len(prose):,} authored TC prose entries")
    return prose


def sanitize_tsv(s: str) -> str:
    return s.replace("\t", " ").replace("\r\n", "<br>").replace("\n", "<br>").replace("\r", "").strip()


def localize_common_sections(html: str, is_abhl: bool) -> str:
    s = html
    # Genre names
    for en_g, tc_g in GENRE_MAP:
        s = s.replace(en_g, tc_g)

    if is_abhl:
        s = s.replace("<b>Stem (Binyan) &amp; Conjugation Paradigm:</b>", "<b>詞幹（Binyan）與詞形變化範式：</b>")
        s = s.replace("<b>Morphological &amp; Syntactic Paradigm:</b>", "<b>詞形與句法範式：</b>")
        s = s.replace("<b>Attested Forms:</b>", "<b>經文實證詞形：</b>")
        s = s.replace("<b>Recurring Collocations &amp; Phrase Patterns:</b>", "<b>常見搭配與慣用語式：</b>")
        s = s.replace("<b>Canonical Distribution:</b>", "<b>正典分布：</b>")
        s = s.replace("<b>Primary Books:</b>", "<b>主要書卷：</b>")
        s = s.replace("<b>Related Root Family:</b>", "<b>同根詞族：</b>")
        # Bilingual stem headers: <p><b>Qal</b> (123×):</p>
        for en_st, tc_st in HEB_STEM_MAP.items():
            s = s.replace(f"<p><b>{en_st}</b>", f"<p><b>{tc_st}</b>")
        # <li> morphological labels
        for en_m, tc_m in HEB_MORPH_MAP.items():
            s = s.replace(f"<li><b>{en_m}</b>", f"<li><b>{tc_m}</b>")
    else:
        s = re.sub(r"<b>Septuagint \(LXX\) Context \(([0-9,]+×)\):</b>", r"<b>七十士譯本（LXX）語境（\1）：</b>", s)
        s = re.sub(r"<b>New Testament \(NT\) Context \(([0-9,]+×)\):</b>", r"<b>新約（NT）語境（\1）：</b>", s)
        s = s.replace("<b>Distribution:</b>", "<b>書卷分布：</b>")
        s = s.replace("<b>Primary Books:</b>", "<b>主要書卷：</b>")
        s = s.replace("<b>LXX Forms:</b>", "<b>七十士譯本實證詞形：</b>")
        s = s.replace("<b>NT Forms:</b>", "<b>新約實證詞形：</b>")
        s = s.replace("<b>LXX Collocations:</b>", "<b>七十士譯本常見搭配：</b>")
        s = s.replace("<b>NT Collocations:</b>", "<b>新約常見搭配：</b>")
        s = s.replace("<b>Related Greek Word Family:</b>", "<b>相關希臘文詞族：</b>")
        s = s.replace("<b>Theological &amp; Semantic Note:</b>", "<b>神學與語義附註：</b>")
        s = s.replace("<b>Lexical &amp; Contextual Note:</b>", "<b>詞彙與語境附註：</b>")
        s = s.replace("<b>Anthropological &amp; Semantic Note:</b>", "<b>人論與語義附註：</b>")
        s = s.replace("<b>Theological &amp; Legal Note:</b>", "<b>神學與律法附註：</b>")
        s = s.replace("<b>Theological &amp; Historical Note:</b>", "<b>神學與歷史附註：</b>")
        # Translate Greek <li><b>...</b> labels deterministically
        s = re.sub(r"(<li><b>)([^<]+)(</b>)", lambda m: f"{m.group(1)}{translate_grk_morph_label(m.group(2))}{m.group(3)}", s)

    # Cross-References
    s = s.replace("<b>Cross-References:</b>", "<b>交叉參考：</b>")
    s = s.replace("<b>People:</b>", "<b>聖經人物：</b>")
    s = s.replace("<b>Locations:</b>", "<b>聖經地名：</b>")
    s = localize_refs_and_books(s)
    return s


def load_tc_notes() -> dict[str, tuple[str, str]]:
    out = {}
    p = os.path.join(SCRATCH, "tc_63_notes_translated.jsonl")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    o = json.loads(line)
                    out[o["id"]] = (sanitize_tsv(o["title_tc"]), sanitize_tsv(o["body_tc"]))
    print(f"Loaded {len(out)} translated TC theological notes")
    return out


def build_tc_tsv(name: str, src_tsv: str, out_tsv: str, prose_map: dict, notes_map: dict,
                 abhl_senses: dict, abgl_nt_senses: dict, abgl_lxx_senses: dict):
    is_abhl = (name == "ABHL-TC")
    out_lines = []
    missing_prose = 0

    with open(src_tsv, encoding="utf-8") as f:
        hdr = f.readline().rstrip("\n")
        out_lines.append(hdr)
        for line in f:
            p = line.rstrip("\n").split("\t")
            eid, es, lex, html = p[0], p[1], p[2], p[3]
            pr = prose_map.get(eid)
            if not pr:
                missing_prose += 1
                continue

            cm_tc = sanitize_tsv(pr["core_meaning_tc"])
            la_tc = sanitize_tsv(pr["outline_html_tc"])
            if la_tc.startswith("<p>") and la_tc.endswith("</p>"):
                la_tc = la_tc[3:-4].strip()

            # 1. Localize header (first <p>...</p>)
            first_end = html.find("</p>") + 4
            hdr_tc = localize_header(html[:first_end], is_abhl)
            rest = html[first_end:]

            # 2. Replace Core Meaning + Corpus Renderings with TC Core Meaning (removing English Corpus Renderings)
            new_core_p = f"<p><b>核心詞義：</b><i>{cm_tc}</i></p>"
            rest, n_c = RE_CORE_BLOCK.subn(lambda _: new_core_p, rest, count=1)
            assert n_c == 1, f"{eid}: Core Meaning block missing"

            # 3. Replace Lexical Analysis with TC Lexical Analysis
            new_la_p = f"<p><b>詞義分析：</b><br>{la_tc}</p>"
            rest, n_l = RE_LA_BLOCK.subn(lambda _: new_la_p, rest, count=1)
            assert n_l == 1, f"{eid}: Lexical Analysis block missing"

            # 4. Replace Accord Bible Contextual Renderings with true TC contextual renderings
            abt_lines = []
            if is_abhl:
                ot_l = render_tc_abt_line("舊約（ABT-TC）", abhl_senses.get(eid, {}))
                if ot_l:
                    abt_lines.append(ot_l)
            else:
                lxx_l = render_tc_abt_line("同心聖經七十士譯本", abgl_lxx_senses.get(eid, {}))
                nt_l = render_tc_abt_line("新約（ABT-TC）", abgl_nt_senses.get(eid, {}))
                if lxx_l:
                    abt_lines.append(lxx_l)
                if nt_l:
                    abt_lines.append(nt_l)

            if abt_lines:
                new_abt_p = f"<p><b>同心聖經語境譯法：</b><br>{'<br>'.join(abt_lines)}</p>"
                if RE_ABT_BLOCK.search(rest):
                    rest = RE_ABT_BLOCK.sub(lambda _: new_abt_p, rest, count=1)
                else:
                    rest = rest.replace(new_la_p, new_la_p + new_abt_p, 1)
            else:
                rest = RE_ABT_BLOCK.sub("", rest, count=1)

            # 5. Rebuild LXX -> NT Bridge in TC for NT & LXX entries
            if (not is_abhl) and RE_BRIDGE_BLOCK.search(rest):
                lxx_s = abgl_lxx_senses.get(eid, {})
                nt_s = abgl_nt_senses.get(eid, {})
                top_lxx = "、".join(k for k, _ in sorted(lxx_s.items(), key=lambda x: (-x[1]["cnt"], x[0]))[:3]) or "—"
                top_nt = "、".join(k for k, _ in sorted(nt_s.items(), key=lambda x: (-x[1]["cnt"], x[0]))[:3]) or "—"
                lxx_tot = sum(v["cnt"] for v in lxx_s.values())
                nt_tot = sum(v["cnt"] for v in nt_s.values())
                bridge_tc = (
                    f"<p><b>七十士譯本 → 新約語義橋接：</b>"
                    f"七十士譯本主要中譯「<i>{html_lib.escape(top_lxx)}</i>」（{lxx_tot:,}×）→ "
                    f"新約主要中譯「<i>{html_lib.escape(top_nt)}</i>」（{nt_tot:,}×）。</p>"
                )
                rest = RE_BRIDGE_BLOCK.sub(lambda _: bridge_tc, rest, count=1)

            # 6. Localize Onomastic Profile, Provenance Note & Special Theological Notes
            if eid in notes_map:
                t_tc, b_tc = notes_map[eid]
                rest = re.sub(
                    r"<p><b>[^<]*Note:</b>.*?</p>",
                    lambda _: f"<p><b>{t_tc}：</b>{b_tc}</p>",
                    rest,
                    count=1,
                    flags=re.DOTALL,
                )
            rest = re.sub(r"<p><b>Onomastic Profile \(v1\.1\):</b>.*?</p>", lambda m: localize_onomastic(m.group(0)), rest, flags=re.DOTALL)
            rest = re.sub(r"<p><small><b>Provenance Note:</b>.*?</small></p>", lambda m: localize_provenance(m.group(0)), rest, flags=re.DOTALL)

            # 7. Localize remaining structural sections, stems, paradigms, books, xrefs
            rest = localize_common_sections(rest, is_abhl)

            full_tc = hdr_tc + rest
            assert "\t" not in full_tc and "\n" not in full_tc, f"{eid}: stray tab/newline"
            p[3] = full_tc
            out_lines.append("\t".join(p))

    assert missing_prose == 0, f"{name}: missing_prose={missing_prose}"
    tmp = out_tsv + ".tmp"
    with open(tmp, "w", encoding="utf-8") as out:
        out.write("\n".join(out_lines) + "\n")
    os.replace(tmp, out_tsv)
    print(f"Wrote {out_tsv}: {len(out_lines)-1:,} Traditional Chinese entries")


def normalize_estrong(es: str) -> str:
    es = es.strip()
    m = re.match(r"^([HG])0*(\d+[A-Za-z]?)$", es)
    if m:
        return f"{m.group(1)}{m.group(2)}"
    return es


def compile_lexicon(tsv_path: str, db_name: str, info_title: str):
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
    shutil.copy2(out1, out2)
    sz = os.path.getsize(out1) / (1024 * 1024)
    print(f"Built {db_name} ({sz:.2f} MB) in {time.time()-t0:.2f}s: {len(primary_rows)+len(es_rows):,} rows (1 info + {len(primary_rows)-1:,} primary + {len(es_rows):,} eStrong)")
    print(f"  -> {out1}")
    print(f"  -> {out2}")


def main():
    prose_map = load_tc_prose()
    notes_map = load_tc_notes()
    abhl_senses, abgl_nt_senses, abgl_lxx_senses = aggregate_tc_renderings()

    abhl_tc_tsv = os.path.join(AB_DIR, "ABHL-TC.tsv")
    abgl_tc_tsv = os.path.join(AB_DIR, "ABGL-TC.tsv")

    build_tc_tsv("ABHL-TC", os.path.join(AB_DIR, "ABHL.tsv"), abhl_tc_tsv, prose_map, notes_map, abhl_senses, abgl_nt_senses, abgl_lxx_senses)
    build_tc_tsv("ABGL-TC", os.path.join(AB_DIR, "ABGL.tsv"), abgl_tc_tsv, prose_map, notes_map, abhl_senses, abgl_nt_senses, abgl_lxx_senses)

    compile_lexicon(abhl_tc_tsv, "ABHL-TC.lexicon", "同心聖經希伯來文詞典（繁體中文版）")
    compile_lexicon(abgl_tc_tsv, "ABGL-TC.lexicon", "同心聖經希臘文詞典（繁體中文版）")


if __name__ == "__main__":
    main()
