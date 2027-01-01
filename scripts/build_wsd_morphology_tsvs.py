#!/usr/bin/env python3
"""Build enriched copies of morphology_refined.tsv and morphology_tc.tsv in
lexicons/ABHL_ABGL/ WITHOUT modifying the original source files.

v2: Stem- & Voice-Aware Word-Sense Disambiguation (WSD) using morphology.sqlite
(read-only) to match Hebrew/Aramaic binyanim (Qal/Niphal/Piel/Pual/Hiphil/Hophal/
Hithpael/Peal/Pael/Haphel/Aphel/etc.) and Greek voices (Active/Middle/Passive).

Adds three columns to each output TSV:
  - GlossContextSpecific            (concise canonical gloss, no sense-number prefix;
                                     falls back to lemma Core Meaning / 核心詞義 when empty)
  - GlossContextSpecificSenseTag    (brief sense tag from ABHL/ABGL Lexical Analysis,
                                     e.g. "II.1: To desire, choose, or intend" or "Core")
  - TranslationContextualSense      (cleaned contextual sense: exact norm_sense_phrase()
                                     for EN; conservative boundary trimming for TC)

Inputs (strictly read-only):
  - /home/eliran/dev/LXX-Rahlfs-1935/28_Refine_Translation_HebrewOT_GreekNT_Gemini/outputs/morphology_refined.tsv
  - /home/eliran/dev/LXX-Rahlfs-1935/29_Traditional_Chinese_Translation_HebrewOT_GreekNT_Gemini/outputs/morphology_tc.tsv
  - /home/eliran/biblemate/data/morphology.sqlite (MorphologyCode, Morphology)
  - lexicons/ABHL_ABGL/mapping_ABHL.tsv, mapping_ABGL.tsv
  - lexicons/ABHL_ABGL/ABHL.tsv, ABGL.tsv, ABHL-TC.tsv, ABGL-TC.tsv

Outputs:
  - lexicons/ABHL_ABGL/morphology_refined.tsv
  - lexicons/ABHL_ABGL/morphology_tc.tsv
"""

import html
import os
import re
import sqlite3
from collections import Counter

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AB_DIR = os.path.join(REPO_ROOT, "lexicons", "ABHL_ABGL")

SRC_EN = "/home/eliran/dev/LXX-Rahlfs-1935/28_Refine_Translation_HebrewOT_GreekNT_Gemini/outputs/morphology_refined.tsv"
SRC_TC = "/home/eliran/dev/LXX-Rahlfs-1935/29_Traditional_Chinese_Translation_HebrewOT_GreekNT_Gemini/outputs/morphology_tc.tsv"
MORPH_DB = "/home/eliran/biblemate/data/morphology.sqlite"

OUT_EN = os.path.join(AB_DIR, "morphology_refined.tsv")
OUT_TC = os.path.join(AB_DIR, "morphology_tc.tsv")

# ---------------------------------------------------------------------------
# 1. Exact EN norm_sense_phrase() from scripts/enrich_abhl_abgl_v1_2.py
# ---------------------------------------------------------------------------
_LEAD_FN_RE = re.compile(
    r"^(?:(?:and|but|or|for|so|then|that|which|who|whom|whose|in|on|at|to|from|of|by|with|into|unto|upon|over|under|through|as|than)\s+)*"
    r"(?:(?:the|a|an|this|that|these|those|my|your|his|her|its|our|their|some|any|no)\s+)*",
    re.IGNORECASE,
)
_TRAIL_FN_RE = re.compile(r"\s+(?:of|to|in|on|at|for|with|from|by)$", re.IGNORECASE)
_CLEAN_PUNCT_RE = re.compile(r"^[\s.,;:!?\"'“”‘’()\[\]—–-]+|[\s.,;:!?\"'“”‘’()\[\]—–-]+$")


def norm_sense_phrase_en(raw: str) -> str:
    s = _CLEAN_PUNCT_RE.sub("", (raw or "").strip())
    if not s:
        return ""
    s_low = s.lower()
    if len(s_low.split()) == 1:
        return s_low
    s2 = _LEAD_FN_RE.sub("", s_low).strip()
    s2 = _TRAIL_FN_RE.sub("", s2).strip()
    s2 = _CLEAN_PUNCT_RE.sub("", s2)
    return s2 if s2 else s_low


# ---------------------------------------------------------------------------
# 2. Scholarly conservative TC boundary trimming
# ---------------------------------------------------------------------------
_TC_PUNCT_RE = re.compile(
    r"^[\s，。；：！？、「」『』\"'“”‘’（）()\[\]《》〈〉—–…·.,;:!?-]+|"
    r"[\s，。；：！？、「」『』\"'“”‘’（）()\[\]《》〈〉—–…·.,;:!?-]+$"
)
# Unambiguous dangling boundary particles ONLY (never negations 不/沒/非/無/未/勿)
_TC_TRAIL_PARTICLES = set("的地得了著過呢嗎吧啊呀啦")
_TC_LEAD_PARTICLES = set("的地得")


def norm_sense_phrase_tc(raw: str) -> str:
    s = _TC_PUNCT_RE.sub("", (raw or "").strip())
    if not s:
        return ""
    if len(s) == 1:
        return s
    s2 = s
    while len(s2) > 1 and s2[0] in _TC_LEAD_PARTICLES:
        s2 = s2[1:].strip()
    while len(s2) > 1 and s2[-1] in _TC_TRAIL_PARTICLES:
        s2 = s2[:-1].strip()
    s2 = _TC_PUNCT_RE.sub("", s2)
    return s2 if s2 else s


# ---------------------------------------------------------------------------
# 3. Morphology stem / voice normalization from morphology.sqlite (read-only)
# ---------------------------------------------------------------------------
# Map canonical stem names found in ABHL/ABHL-TC prose -> morphology.sqlite code
_STEM_ALIAS = {
    "qal": "qal",
    "niphal": "nif", "nifal": "nif", "nif‘al": "nif", "nif'al": "nif",
    "piel": "piel", "pi“el": "piel", "pi'el": "piel",
    "pual": "pual", "pu“al": "pual", "pu'al": "pual",
    "hiphil": "hif", "hifil": "hif", "hif‘il": "hif", "hif'il": "hif",
    "hophal": "hof", "hofil": "hof", "hofal": "hof", "hof‘al": "hof", "hof'al": "hof",
    "hithpael": "hit", "hitpael": "hit", "hitpa‘el": "hit", "hitpa'el": "hit",
    "hithpolel": "htpo", "hitpolel": "htpo",
    "hithpoel": "htpo", "hitpoel": "htpo",
    "hithpalpel": "hit",
    "hishtaphel": "hsht", "hishtaf": "hsht",
    "polel": "poel", "poel": "poel", "polal": "poal", "poal": "poal",
    "pilpel": "piel", "polpal": "pual",
    "nithpael": "nit", "nitpael": "nit",
    "hotpaal": "hotp", "hothpaal": "hotp",
    "tifel": "tif", "shafel": "shaf", "shaphel": "shaf",
    "peal": "peal", "peil": "peil", "pael": "pael",
    "haphel": "haf", "hafel": "haf", "aphel": "afel", "afel": "afel",
    "hithpeel": "htpe", "ithpeel": "etpe", "ithpaal": "etpa",
    "hithpaal": "htpa", "ethpaal": "etpa", "ethpeel": "etpe",
    "pasq": "pasq",
}

_STEM_NAMES_RE = re.compile(
    r"\b(" + "|".join(sorted((re.escape(k) for k in _STEM_ALIAS), key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

_BARE_STEM_ONLY_SET = set(_STEM_ALIAS.keys()) | {
    "qal passive", "pass. ptc.", "passive participle", "active participle",
    "基本幹", "被動幹", "反身幹", "被動／反身幹", "加強幹", "加強被動幹", "使役幹", "使役被動幹",
}

# Leading stem prefix regex (handles both EN "Qal: ..." and TC "Qal（基本幹）：...")
_STEM_LEAD_RE = re.compile(
    r"^(?:(?:" + "|".join(sorted((re.escape(k) for k in _STEM_ALIAS), key=len, reverse=True)) + r")"
    r"(?:\s*(?:&|and|與)\s*(?:" + "|".join(sorted((re.escape(k) for k in _STEM_ALIAS), key=len, reverse=True)) + r"))*"
    r"(?:\s*[（(][^）)]{1,24}[）)])*\s*[:：—–-]*\s*)+",
    re.IGNORECASE,
)


def extract_prose_stems(plain: str) -> set:
    stems = set()
    # Look specifically at the lead segment (first 80 chars) to avoid capturing
    # incidental cross-stem mentions inside parentheses or comparisons
    lead = plain[:80]
    for m in _STEM_NAMES_RE.finditer(lead):
        stems.add(_STEM_ALIAS[m.group(1).lower()])
    return stems


def extract_prose_voices(plain: str) -> set:
    low = plain[:120].lower()
    voices = set()
    if re.search(r"\bactive\b", low) or "主動" in low:
        voices.add("active")
    if re.search(r"\bmiddle\b", low) or "關身" in low or "中間" in low:
        voices.add("middle")
    if re.search(r"\bpassive\b", low) or "被動" in low:
        voices.add("passive")
    return voices


def load_morphology_features() -> dict:
    """Returns dict: GlobalID -> (ot_stem_code_or_empty, nt_voice_or_empty)"""
    feats = {}
    conn = sqlite3.connect(f"file:{MORPH_DB}?mode=ro", uri=True)
    cur = conn.execute(
        "SELECT GlobalID, Book, MorphologyCode, Morphology FROM morphology "
        "WHERE MorphologyCode LIKE 'verb.%' OR Morphology LIKE 'Verb,%'"
    )
    for gid, b, mc, morph in cur:
        if not gid:
            continue
        if b <= 39:
            parts = (mc or "").split(".")
            if len(parts) >= 2 and parts[0] == "verb":
                feats[gid] = (parts[1].lower(), "")
        else:
            parts = (morph or "").split(",")
            if len(parts) >= 3:
                vl = parts[2].lower()
                if "either" in vl or ("middle" in vl and "passive" in vl):
                    feats[gid] = ("", "mp")
                elif "passive" in vl:
                    feats[gid] = ("", "passive")
                elif "middle" in vl:
                    feats[gid] = ("", "middle")
                elif "active" in vl:
                    feats[gid] = ("", "active")
    conn.close()
    return feats


# ---------------------------------------------------------------------------
# 4. Book-name parsers for explicit verse citations in ABHL / ABGL prose
# ---------------------------------------------------------------------------
BOOK_MAP_EN = {
    "Gen": 1, "Exod": 2, "Ex": 2, "Lev": 3, "Num": 4, "Deut": 5,
    "Josh": 6, "Judg": 7, "Ruth": 8, "1Sam": 9, "2Sam": 10,
    "1Kgs": 11, "2Kgs": 12, "1Chr": 13, "2Chr": 14, "Ezra": 15, "Neh": 16,
    "Esth": 17, "Job": 18, "Ps": 19, "Pss": 19, "Prov": 20, "Eccl": 21,
    "Song": 22, "Isa": 23, "Jer": 24, "Lam": 25, "Ezek": 26, "Dan": 27,
    "Hos": 28, "Joel": 29, "Amos": 30, "Obad": 31, "Jonah": 32, "Mic": 33,
    "Nah": 34, "Hab": 35, "Zeph": 36, "Hag": 37, "Zech": 38, "Mal": 39,
    "Matt": 40, "Mark": 41, "Luke": 42, "John": 43, "Acts": 44, "Rom": 45,
    "1Cor": 46, "2Cor": 47, "Gal": 48, "Eph": 49, "Phil": 50, "Col": 51,
    "1Thess": 52, "2Thess": 53, "1Tim": 54, "2Tim": 55, "Titus": 56, "Phlm": 57,
    "Heb": 58, "Jas": 59, "1Pet": 60, "2Pet": 61, "1John": 62, "2John": 63,
    "3John": 64, "Jude": 65, "Rev": 66,
}

BOOK_MAP_TC = {
    "創": 1, "出": 2, "利": 3, "民": 4, "申": 5, "書": 6, "士": 7, "得": 8,
    "撒上": 9, "撒下": 10, "王上": 11, "王下": 12, "代上": 13, "代下": 14,
    "拉": 15, "尼": 16, "斯": 17, "伯": 18, "詩": 19, "箴": 20, "傳": 21, "歌": 22,
    "賽": 23, "耶": 24, "哀": 25, "結": 26, "但": 27, "何": 28, "珥": 29, "摩": 30,
    "俄": 31, "拿": 32, "彌": 33, "鴻": 34, "哈": 35, "番": 36, "該": 37, "亞": 38, "瑪": 39,
    "太": 40, "可": 41, "路": 42, "約": 43, "徒": 44, "羅": 45, "林前": 46, "林後": 47,
    "加": 48, "弗": 49, "腓": 50, "西": 51, "帖前": 52, "帖後": 53, "提前": 54, "提後": 55,
    "多": 56, "門": 57, "來": 58, "雅": 59, "彼前": 60, "彼後": 61, "約一": 62, "約二": 63,
    "約三": 64, "猶": 65, "啟": 66,
}

_EN_REF_RE = re.compile(
    r"\b(" + "|".join(sorted(BOOK_MAP_EN.keys(), key=len, reverse=True)) + r")\s+(\d+):(\d+)(?:[–-](\d+))?"
)
_TC_REF_RE = re.compile(
    r"(" + "|".join(sorted(BOOK_MAP_TC.keys(), key=len, reverse=True)) + r")\s*(\d+):(\d+)(?:[–-](\d+))?"
)


def extract_refs(text: str, is_tc: bool) -> set:
    refs = set()
    rx = _TC_REF_RE if is_tc else _EN_REF_RE
    bmap = BOOK_MAP_TC if is_tc else BOOK_MAP_EN
    for m in rx.finditer(text):
        b = bmap.get(m.group(1))
        if not b:
            continue
        c = int(m.group(2))
        v1 = int(m.group(3))
        v2 = int(m.group(4)) if m.group(4) else v1
        if v2 >= v1 and (v2 - v1) <= 25:
            for v in range(v1, v2 + 1):
                refs.add((b, c, v))
        else:
            refs.add((b, c, v1))
    return refs


# ---------------------------------------------------------------------------
# 5. Sense parser for ABHL / ABGL / ABHL-TC / ABGL-TC
# ---------------------------------------------------------------------------
_CORE_RE = re.compile(r"<b>(?:Core Meaning|核心詞義)[：:]*</b>\s*<i>(.*?)</i>", re.DOTALL)
_LA_RE = re.compile(r"<b>(?:Lexical Analysis|詞義分析)[：:]*</b><br>(.*?)</p>", re.DOTALL)
_TAG_RE = re.compile(r"<[^>]+>")
_ROMAN_MARKER_RE = re.compile(r"^<b>([IVX]+)\.?</b>\s*(.*)$", re.DOTALL)
_NUM_MARKER_RE = re.compile(r"^<b>(\d+)\.?</b>\s*(.*)$", re.DOTALL)
_LET_MARKER_RE = re.compile(r"^<b>([a-z])\.?</b>\s*(.*)$", re.DOTALL)
_ITALIC_RE = re.compile(r"<i>([^<]{1,60})</i>")
_TC_QUOTE_RE = re.compile(r"[「『]([^」』]{1,24})[」』]")

_EN_STOP = {
    "a", "an", "the", "of", "to", "in", "on", "at", "for", "with", "from", "by",
    "and", "or", "but", "as", "is", "are", "was", "were", "be", "been", "being",
    "that", "this", "these", "those", "it", "its", "esp", "cf", "lit", "fig",
    "sense", "often", "used", "into", "unto", "upon", "over", "under",
    "one", "another", "something", "someone", "his", "her", "their", "our", "your",
    "not", "no", "also", "more", "than", "when", "who", "whom", "which", "where",
    "will", "can", "may", "shall", "should", "would", "denoting", "denotes",
    "expressing", "expresses", "marking", "marks", "object", "clause",
}


def strip_html(s: str) -> str:
    return html.unescape(_TAG_RE.sub("", s)).replace("&nbsp;", " ").strip()


def en_stem(w: str) -> str:
    w = w.lower().strip(".,;:!?\"'()[]—–-/")
    if len(w) <= 3:
        return w
    for suf in ("ingly", "ation", "ition", "ment", "ness", "less", "able", "ible", "ing", "ied", "ies", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            if suf in ("ied", "ies"):
                return w[:-3] + "y"
            return w[:-len(suf)]
    return w


def tokenize_en(text: str) -> set:
    out = set()
    for w in re.findall(r"[A-Za-z][A-Za-z'-]*", text.lower()):
        if w in _EN_STOP or len(w) < 2:
            continue
        out.add(w)
        out.add(en_stem(w))
    return out


def is_bare_stem_text(t: str) -> bool:
    tl = re.sub(r"[\s:：;；,.()（）\[\]]+", " ", (t or "").lower()).strip()
    if not tl:
        return True
    return tl in _BARE_STEM_ONLY_SET


def make_short_label_en(text_plain: str, fallback: str) -> tuple[str, bool]:
    """Returns (clean_label, is_stem_only_header)."""
    t = re.sub(r"\([^)]*\)", "", text_plain)
    t = re.sub(r"\s+", " ", t).strip(" ;:,.-–—")
    # Strip leading stem label like "Qal:", "Niphal:", "Piel & Pual:"
    m_stem = _STEM_LEAD_RE.match(t)
    stem_label = ""
    if m_stem:
        stem_label = m_stem.group(0).strip(" :：—–-")
        t = t[m_stem.end():].strip(" ;:,.-–—")
    if not t:
        return (fallback if fallback else stem_label), True
    for sep in (":", ";", "—"):
        if sep in t:
            head = t.split(sep, 1)[0].strip(" ,.-")
            if 2 <= len(head) <= 44 and not is_bare_stem_text(head):
                t = head
                break
    words = t.split()
    if len(words) > 6:
        t = " ".join(words[:6]).rstrip(" ,;:-–—")
        while len(t.split()) > 1 and t.split()[-1].lower() in {
            "a", "an", "the", "of", "to", "in", "on", "at", "for", "with", "from", "by", "and", "or", "as", "still"
        }:
            t = " ".join(t.split()[:-1]).rstrip(" ,;:-–—")
    # Also avoid trailing dangling verb/conjunction fragments
    if is_bare_stem_text(t):
        return (fallback if fallback else t), True
    return t, False


def make_short_label_tc(text_plain: str, fallback: str) -> tuple[str, bool]:
    """Returns (clean_label, is_stem_only_header)."""
    t = re.sub(r"[（(][^）)]*[）)]", "", text_plain)
    t = re.sub(r"\s+", "", t).strip("；：，。、—–-")
    m_stem = _STEM_LEAD_RE.match(t)
    if m_stem:
        t = t[m_stem.end():].strip(" ：；，。、—–-")
    if not t:
        return fallback, True
    for sep in ("：", "；", "。", "—", "，"):
        if sep in t:
            head = t.split(sep, 1)[0].strip("，、 ")
            if 1 <= len(head) <= 18 and not is_bare_stem_text(head):
                t = head
                break
    if len(t) > 18:
        sub = t[:18]
        cut = sub.rfind("、")
        t = sub[:cut] if cut >= 2 else sub.rstrip("，、或及與的 ")
    if is_bare_stem_text(t):
        return fallback, True
    return t, False


def parse_lexicon(path: str, is_tc: bool) -> dict:
    """Returns dict: aid -> {'core': str, 'senses': list[dict]}"""
    out = {}
    with open(path, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 4:
                continue
            aid, entry_html = p[0].strip(), p[3]
            m_core = _CORE_RE.search(entry_html)
            core = strip_html(m_core.group(1)) if m_core else ""
            core = re.sub(r"\s+", " ", core).strip()

            m_la = _LA_RE.search(entry_html)
            senses = []
            if m_la:
                raw_la = m_la.group(1)
                norm_la = re.sub(r"(?<!^)(?<!<br>)\s+(<b>(?:[IVX]+|\d+|[a-z])\.?</b>)", r"<br>\1", raw_la)
                parts = [seg.strip() for seg in re.split(r"<br\s*/?>", norm_la) if seg.strip()]

                cur_roman = ""
                cur_roman_stems = set()
                cur_num = ""
                cur_num_stems = set()

                for seg in parts:
                    seg_clean = re.sub(r"^(?:&nbsp;|\s)+", "", seg)
                    mr = _ROMAN_MARKER_RE.match(seg_clean)
                    mn = _NUM_MARKER_RE.match(seg_clean)
                    ml = _LET_MARKER_RE.match(seg_clean)
                    if mr:
                        cur_roman = mr.group(1)
                        cur_num = ""
                        cur_num_stems = set()
                        body_html = mr.group(2)
                        plain_b = strip_html(body_html)
                        cur_roman_stems = extract_prose_stems(plain_b)
                        if plain_b.lower().startswith("syntax:") or plain_b.startswith("句法："):
                            continue
                        sid = cur_roman
                        stems = set(cur_roman_stems)
                    elif mn:
                        cur_num = mn.group(1)
                        body_html = mn.group(2)
                        plain_b = strip_html(body_html)
                        own_stems = extract_prose_stems(plain_b)
                        cur_num_stems = own_stems if own_stems else set(cur_roman_stems)
                        sid = f"{cur_roman}.{cur_num}" if cur_roman else cur_num
                        stems = set(cur_num_stems)
                    elif ml and (cur_num or cur_roman):
                        body_html = ml.group(2)
                        plain_b = strip_html(body_html)
                        own_stems = extract_prose_stems(plain_b)
                        stems = own_stems if own_stems else (set(cur_num_stems) or set(cur_roman_stems))
                        base = f"{cur_roman}.{cur_num}" if (cur_roman and cur_num) else (cur_num or cur_roman)
                        sid = f"{base}.{ml.group(1)}"
                    else:
                        continue

                    plain = strip_html(body_html)
                    if not plain:
                        continue

                    refs = extract_refs(plain, is_tc=is_tc)
                    voices = extract_prose_voices(plain)

                    if is_tc:
                        attested = []
                        plain_no_paren = re.sub(r"[（(][^）)]*[)）]", "", plain)
                        for q in _TC_QUOTE_RE.findall(plain_no_paren):
                            for tok in re.split(r"[、，,/；;]", q):
                                tok_n = norm_sense_phrase_tc(tok)
                                if tok_n and not is_bare_stem_text(tok_n):
                                    attested.append(tok_n)
                        label, is_hdr = make_short_label_tc(plain, core)
                        gloss_c = label if label else core
                        # Avoid picking a parenthetical epithet like "創造主" for a verb lemma
                        senses.append({
                            "id": sid,
                            "label": label,
                            "gloss": gloss_c,
                            "plain": plain,
                            "attested": set(attested),
                            "refs": refs,
                            "stems": stems,
                            "voices": voices,
                            "is_hdr": is_hdr,
                            "neg_hint": any(k in plain for k in ("否定", "拒絕", "不願", "不肯", "推辭")),
                        })
                    else:
                        attested = []
                        for it in _ITALIC_RE.findall(body_html):
                            it_clean = strip_html(it)
                            if is_bare_stem_text(it_clean):
                                continue
                            for tok in re.split(r"[,;/]", it_clean):
                                tok_n = norm_sense_phrase_en(tok)
                                if tok_n and len(tok_n) >= 2 and re.search(r"[a-z]", tok_n) and not is_bare_stem_text(tok_n):
                                    attested.append(tok_n)
                        label, is_hdr = make_short_label_en(plain, core)
                        gloss_c = label if label else core
                        senses.append({
                            "id": sid,
                            "label": label,
                            "gloss": gloss_c,
                            "plain": plain.lower(),
                            "tokens": tokenize_en(plain),
                            "attested": set(attested),
                            "refs": refs,
                            "stems": stems,
                            "voices": voices,
                            "is_hdr": is_hdr,
                            "neg_hint": any(k in plain.lower() for k in ("refus", "negat", "unwilling", "decline")),
                        })

            out[aid] = {"core": core, "senses": senses}
    return out


# ---------------------------------------------------------------------------
# 6. Stem- & Voice-Aware Disambiguation (EN & TC)
# ---------------------------------------------------------------------------
_EN_NEG_WORDS = {"refuse", "refused", "refusing", "refuses", "unwilling", "decline", "declined", "not", "never"}
_TC_NEG_WORDS = ("拒絕", "不願", "不肯", "不欲", "推辭", "不")


def disambiguate_en(info: dict, ns: str, raw_tr: str, bcv: tuple, ot_stem: str, nt_voice: str):
    core = info["core"] if info else ""
    senses = info["senses"] if info else []
    if not ns:
        return core, "Core"
    if not senses:
        return (core if core else ns), "Core"

    # Filter out bare stem-only headers if real leaf senses exist
    leaf_senses = [s for s in senses if not s["is_hdr"]]
    cand_senses = leaf_senses if leaf_senses else senses

    if len(cand_senses) == 1:
        s0 = cand_senses[0]
        if s0["is_hdr"]:
            return (core if core else ns), "Core"
        return (s0["gloss"] or core or ns), f"{s0['id']}: {s0['label']}"

    ns_toks = tokenize_en(ns)
    ns_stems = {en_stem(w) for w in ns.split() if len(w) >= 2}
    is_neg = any(w in _EN_NEG_WORDS for w in ns.split()) or raw_tr.lower().startswith(("not ", "never "))

    best_score = -999.0
    best_s = None
    best_matched_att = None

    for s in cand_senses:
        score = 0.0
        matched_att = None

        # 1. Explicit verse citation match inside this sense (strongest signal)
        if bcv in s["refs"]:
            score += 10.0

        # 2. Stem agreement / mismatch bonus for Hebrew/Aramaic verbs
        if ot_stem and s["stems"]:
            if ot_stem in s["stems"]:
                score += 8.0
            else:
                score -= 6.0

        # 3. Voice agreement for Greek verbs
        if nt_voice and nt_voice != "mp" and s["voices"]:
            if nt_voice in s["voices"]:
                score += 2.5

        # 4. Attested rendering phrase match
        if ns in s["attested"]:
            score += 6.0
            matched_att = ns
        else:
            for att in s["attested"]:
                if len(att) < 2:
                    continue
                if re.search(r"\b" + re.escape(att) + r"\b", ns) or (
                    len(ns) >= 3 and re.search(r"\b" + re.escape(ns) + r"\b", att)
                ):
                    score += 3.0
                    matched_att = att
                    break
                att_stems = {en_stem(w) for w in att.split() if len(w) >= 3}
                if att_stems and ns_stems and (att_stems & ns_stems):
                    score += 2.2
                    if matched_att is None:
                        matched_att = att

        # 5. Token overlap with definition prose
        tok_hit = len(ns_toks & s["tokens"])
        if tok_hit:
            score += min(tok_hit * 1.2, 4.8)

        # 6. Negation polarity bonus
        if is_neg and s["neg_hint"]:
            score += 5.0

        # 7. Specificity bonus for sub-senses (I.a / II.1 beats I / II)
        if "." in s["id"]:
            score += 0.3

        if score > best_score:
            best_score = score
            best_s = s
            best_matched_att = matched_att

    if best_s is not None and best_score >= 1.2 and not best_s["is_hdr"]:
        gloss = best_matched_att if best_matched_att else (best_s["gloss"] or core or ns)
        if is_bare_stem_text(gloss):
            gloss = core if core else ns
        tag = f"{best_s['id']}: {best_s['label']}"
        return gloss, tag

    return (core if core else ns), "Core"


def disambiguate_tc(info: dict, ns: str, raw_tr: str, bcv: tuple, ot_stem: str, nt_voice: str):
    core = info["core"] if info else ""
    senses = info["senses"] if info else []
    if not ns:
        return core, "核心詞義"
    if not senses:
        return (core if core else ns), "核心詞義"

    leaf_senses = [s for s in senses if not s["is_hdr"]]
    cand_senses = leaf_senses if leaf_senses else senses

    if len(cand_senses) == 1:
        s0 = cand_senses[0]
        if s0["is_hdr"]:
            return (core if core else ns), "核心詞義"
        return (s0["gloss"] or core or ns), f"{s0['id']}: {s0['label']}"

    is_neg = any(k in raw_tr for k in _TC_NEG_WORDS)
    best_score = -999.0
    best_s = None
    best_matched_att = None

    for s in cand_senses:
        score = 0.0
        matched_att = None

        if bcv in s["refs"]:
            score += 10.0

        if ot_stem and s["stems"]:
            if ot_stem in s["stems"]:
                score += 8.0
            else:
                score -= 6.0

        if nt_voice and nt_voice != "mp" and s["voices"]:
            if nt_voice in s["voices"]:
                score += 2.5

        if ns in s["attested"]:
            score += 6.0
            matched_att = ns
        else:
            for att in s["attested"]:
                if att and (att in ns or ns in att):
                    score += 3.0
                    matched_att = att
                    break

        if len(ns) >= 1:
            chars = set(ch for ch in ns if "\u4e00" <= ch <= "\u9fff")
            if chars:
                label_hits = sum(1 for ch in chars if ch in s["label"])
                plain_hits = sum(1 for ch in chars if ch in s["plain"])
                score += label_hits * 1.1 + min(plain_hits * 0.4, 2.0)

        if is_neg and s["neg_hint"]:
            score += 4.0

        if "." in s["id"]:
            score += 0.3

        if score > best_score:
            best_score = score
            best_s = s
            best_matched_att = matched_att

    if best_s is not None and best_score >= 1.5 and not best_s["is_hdr"]:
        gloss = best_matched_att if best_matched_att else (best_s["gloss"] or core or ns)
        if is_bare_stem_text(gloss):
            gloss = core if core else ns
        tag = f"{best_s['id']}: {best_s['label']}"
        return gloss, tag

    return (core if core else ns), "核心詞義"


def load_wid_map(fname: str) -> dict:
    out = {}
    with open(os.path.join(AB_DIR, fname), encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 7:
                out[int(p[0])] = p[6].strip()
    return out


def sanitize_cell(s: str) -> str:
    return (s or "").replace("\t", " ").replace("\r", " ").replace("\n", " ").strip()


_EN_PROSE_LEAD_RE = re.compile(
    r"^(?:used\b|denot(?:es|ing)\b|refer(?:s|ring)\b|mark(?:s|ing)\b|express(?:es|ing)\b|"
    r"appl(?:ied|ies)\b|designat(?:es|ing)\b|signif(?:ies|ying)\b|describ(?:es|ing)\b|"
    r"indicat(?:es|ing)\b|form(?:ed|s)\b|deriv(?:ed|es)\b|lit\.|esp\.|cf\.|properly\b|"
    r"primary\b|principal\b|the\s+definite\s+article\b|definite\s+article\b|"
    r"definite\s+direct\s+object\s+marker\b|direct\s+object\s+marker\b|"
    r"narrative\s+consecutive\b|coordinating\b|emphatic\b|intensive\b|"
    r"locative\b|temporal\b|adversative\b|causative\b|reflexive\b|passive\b)",
    re.IGNORECASE,
)
_EN_DANGLING_TAIL = {
    "a", "an", "the", "of", "to", "in", "on", "at", "for", "with", "from", "by",
    "and", "or", "but", "as", "is", "are", "was", "were", "be", "been", "into",
    "unto", "upon", "over", "under", "its", "his", "her", "their", "our", "your",
}


def _clean_en_head(s: str) -> str:
    t = re.sub(r"\([^)]*\)", "", (s or "")).strip()
    t = re.sub(r"\s+", " ", t).strip(" ;:,.-–—\"'“”‘’")
    if not t:
        return ""
    low = t.lower()
    if "direct object marker" in low:
        return "[object marker]"
    if "definite article" in low:
        return "the"
    # Take first item of comma/semicolon/slash gloss list
    for sep in (";", ",", "/"):
        if sep in t:
            head = t.split(sep, 1)[0].strip(" ;:,.-–—\"'“”‘’")
            if head:
                t = head
                break
    return t


def _trim_en_words(t: str, max_words: int = 3) -> str:
    words = t.split()
    if len(words) > max_words:
        words = words[:max_words]
    while len(words) > 1 and words[-1].lower().strip(".,;:") in _EN_DANGLING_TAIL:
        words.pop()
    return " ".join(words).strip(" ;:,.-–—")


def make_concise_gloss_en(gloss: str, core: str, ns: str) -> str:
    g_raw = (gloss or "").strip()
    if not g_raw:
        g_raw = (core or "").strip() or (ns or "").strip()
    if not g_raw:
        return ""

    head = _clean_en_head(g_raw)
    if head in ("[object marker]", "the"):
        return head

    is_prose = bool(_EN_PROSE_LEAD_RE.search(head)) or len(head.split()) > 3
    if not is_prose and head:
        return _trim_en_words(head, 3)

    # Try concise core meaning head first
    c_head = _clean_en_head(core)
    if c_head in ("[object marker]", "the"):
        return c_head
    if c_head and not _EN_PROSE_LEAD_RE.search(c_head) and len(c_head.split()) <= 3:
        return _trim_en_words(c_head, 3)

    # Try concise contextual sense (ns)
    ns_clean = (ns or "").strip()
    if ns_clean and len(ns_clean.split()) <= 3:
        return ns_clean

    # Fall back to trimmed head
    return _trim_en_words(head or c_head or ns_clean, 3)


_TC_PROSE_MARKERS = (
    "專指", "聖經傳統", "詞源", "用於", "用以", "表示", "代表", "標記", "連於",
    "對應", "常見", "泛指", "原意", "亦作", "副詞", "連詞", "介詞", "代詞",
    "動詞", "名詞", "形容詞", "詞根", "敘事連續", "強調或尊稱", "主要的", "指",
)
_TC_FOREIGN_RE = re.compile(r"[\u0590-\u05FF\u0370-\u03FF\u1F00-\u1FFFA-Za-z]")


_TC_COORD_MOD_RE = re.compile(r"[^、；：。，]+[或及與][^、；：。，]+(?<!目)的([^、；：。，]{1,4})$")


def _clean_tc_head(s: str) -> str:
    t = re.sub(r"[（(][^）)]*[)）]", "", (s or "")).strip()
    t = re.sub(r"[「『」』]", "", t)
    t = re.sub(r"\s+", "", t).strip("；：，。、—–-/／")
    if not t:
        return ""
    if "受詞標記" in t:
        return "受詞標記"
    if t == "定冠詞" or t.startswith("定冠詞"):
        return "定冠詞"
    for sep in ("；", "：", "。", "，", "／", "/"):
        if sep in t:
            head = t.split(sep, 1)[0].strip("；：，。、—–- ")
            if head:
                t = head
                break
    if "、" in t:
        parts = [p.strip("；：，。、—–- ") for p in t.split("、") if p.strip("；：，。、—–- ")]
        if len(parts) >= 2 and "的" not in parts[0]:
            mm = _TC_COORD_MOD_RE.search(parts[1])
            if mm:
                return mm.group(1)
        if parts:
            t = parts[0]
    return t


def _is_tc_prose(t: str) -> bool:
    if not t:
        return True
    if t == "受詞標記" or t == "定冠詞":
        return False
    if len(t) > 4:
        return True
    if _TC_FOREIGN_RE.search(t):
        return True
    return any(m in t for m in _TC_PROSE_MARKERS)


def make_concise_gloss_tc(gloss: str, core: str, ns: str) -> str:
    g_raw = (gloss or "").strip()
    if not g_raw:
        g_raw = (core or "").strip() or (ns or "").strip()
    if not g_raw:
        return ""

    head = _clean_tc_head(g_raw)
    if head in ("受詞標記", "定冠詞"):
        return head

    if not _is_tc_prose(head):
        return head

    # Try stripping modifier before 的 (e.g. 宇宙創造的起初 -> 起初)
    if "的" in head:
        tail = head.rsplit("的", 1)[-1].strip()
        if 1 <= len(tail) <= 4 and not _is_tc_prose(tail):
            return tail

    # Try concise core meaning head
    c_head = _clean_tc_head(core)
    if c_head in ("受詞標記", "定冠詞"):
        return c_head
    if not _is_tc_prose(c_head):
        return c_head

    # Try concise contextual sense (ns)
    ns_clean = (ns or "").strip()
    if 1 <= len(ns_clean) <= 4 and not _TC_FOREIGN_RE.search(ns_clean):
        return ns_clean

    # Safe fallback trim
    out = c_head or head or ns_clean
    if "的" in out:
        tail = out.rsplit("的", 1)[-1].strip()
        if 1 <= len(tail) <= 4:
            return tail
    return out[:4] if len(out) > 4 else out


def process_en(ot_map, nt_map, morph_feats):
    print("Parsing ABHL.tsv & ABGL.tsv...")
    lex = {}
    lex.update(parse_lexicon(os.path.join(AB_DIR, "ABHL.tsv"), is_tc=False))
    lex.update(parse_lexicon(os.path.join(AB_DIR, "ABGL.tsv"), is_tc=False))
    multi = sum(1 for v in lex.values() if len(v["senses"]) >= 2)
    stem_tagged = sum(1 for v in lex.values() for s in v["senses"] if s["stems"])
    print(f"  Loaded {len(lex):,} EN lemmas ({multi:,} multi-sense, {stem_tagged:,} stem-tagged senses)")

    stats = Counter()
    with open(SRC_EN, encoding="utf-8") as fin, open(OUT_EN, "w", encoding="utf-8") as fout:
        hdr = fin.readline().rstrip("\n")
        fout.write(
            f"{hdr}\tGlossContextSpecificConcise\tGlossContextSpecific\t"
            f"GlossContextSpecificSenseTag\tTranslationContextualSense\n"
        )
        for line in fin:
            p = line.rstrip("\n").split("\t")
            if len(p) < 6:
                continue
            gid, b_s, w_s, c_s, v_s, tr = p[0], p[1], p[2], p[3], p[4], p[5]
            b, wid, c, v = int(b_s), int(w_s), int(c_s), int(v_s)
            aid = ot_map.get(wid, "") if b <= 39 else nt_map.get(wid, "")
            info = lex.get(aid)
            core = info["core"] if info else ""
            ot_stem, nt_voice = morph_feats.get(gid, ("", ""))
            ns = norm_sense_phrase_en(tr)
            gloss, tag = disambiguate_en(info, ns, tr, (b, c, v), ot_stem, nt_voice)
            concise = make_concise_gloss_en(gloss, core, ns)
            stats["total"] += 1
            if not ns:
                stats["empty_tr_fallback"] += 1
            elif tag == "Core":
                stats["core_fallback"] += 1
            else:
                stats["sense_matched"] += 1
            fout.write(
                f"{gid}\t{b_s}\t{w_s}\t{c_s}\t{v_s}\t{tr}\t"
                f"{sanitize_cell(concise)}\t{sanitize_cell(gloss)}\t"
                f"{sanitize_cell(tag)}\t{sanitize_cell(ns)}\n"
            )
    print(f"Wrote {OUT_EN}: {dict(stats)}")


def process_tc(ot_map, nt_map, morph_feats):
    print("Parsing ABHL-TC.tsv & ABGL-TC.tsv...")
    lex = {}
    lex.update(parse_lexicon(os.path.join(AB_DIR, "ABHL-TC.tsv"), is_tc=True))
    lex.update(parse_lexicon(os.path.join(AB_DIR, "ABGL-TC.tsv"), is_tc=True))
    multi = sum(1 for v in lex.values() if len(v["senses"]) >= 2)
    stem_tagged = sum(1 for v in lex.values() for s in v["senses"] if s["stems"])
    print(f"  Loaded {len(lex):,} TC lemmas ({multi:,} multi-sense, {stem_tagged:,} stem-tagged senses)")

    stats = Counter()
    with open(SRC_TC, encoding="utf-8") as fin, open(OUT_TC, "w", encoding="utf-8") as fout:
        hdr = fin.readline().rstrip("\n")
        fout.write(
            f"{hdr}\tGlossContextSpecificConcise\tGlossContextSpecific\t"
            f"GlossContextSpecificSenseTag\tTranslationContextualSense\n"
        )
        for line in fin:
            p = line.rstrip("\n").split("\t")
            if len(p) < 7:
                continue
            gid, b_s, w_s, c_s, v_s, tr, ic = p[0], p[1], p[2], p[3], p[4], p[5], p[6]
            b, wid, c, v = int(b_s), int(w_s), int(c_s), int(v_s)
            aid = ot_map.get(wid, "") if b <= 39 else nt_map.get(wid, "")
            info = lex.get(aid)
            core = info["core"] if info else ""
            ot_stem, nt_voice = morph_feats.get(gid, ("", ""))
            ns = norm_sense_phrase_tc(tr)
            gloss, tag = disambiguate_tc(info, ns, tr, (b, c, v), ot_stem, nt_voice)
            concise = make_concise_gloss_tc(gloss, core, ns)
            stats["total"] += 1
            if not ns:
                stats["empty_tr_fallback"] += 1
            elif tag == "核心詞義":
                stats["core_fallback"] += 1
            else:
                stats["sense_matched"] += 1
            fout.write(
                f"{gid}\t{b_s}\t{w_s}\t{c_s}\t{v_s}\t{tr}\t{ic}\t"
                f"{sanitize_cell(concise)}\t{sanitize_cell(gloss)}\t"
                f"{sanitize_cell(tag)}\t{sanitize_cell(ns)}\n"
            )
    print(f"Wrote {OUT_TC}: {dict(stats)}")


def main():
    ot_map = load_wid_map("mapping_ABHL.tsv")
    nt_map = load_wid_map("mapping_ABGL.tsv")
    print(f"Loaded maps: OT={len(ot_map):,}, NT={len(nt_map):,}")
    print("Loading OT verb stems & NT verb voices from morphology.sqlite (read-only)...")
    morph_feats = load_morphology_features()
    print(f"  Loaded {len(morph_feats):,} verb morphology features")
    process_en(ot_map, nt_map, morph_feats)
    process_tc(ot_map, nt_map, morph_feats)


if __name__ == "__main__":
    main()
