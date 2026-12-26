#!/usr/bin/env python3
"""Generate accurate lemma-level transliteration & pronunciation datasets for all
ABHL (8,728) and ABGL (15,122) entries, update ABHL.tsv & ABGL.tsv headers,
and recompile ABHL.lexicon & ABGL.lexicon.

Outputs:
  - lexicons/ABHL_ABGL/transliteration_ABHL.tsv
  - lexicons/ABHL_ABGL/transliteration_ABGL.tsv
  - Updated headers in lexicons/ABHL_ABGL/ABHL.tsv and ABGL.tsv
  - Recompiled ABHL.lexicon & ABGL.lexicon in lexicons/lexicons/ and ~/biblemate/data/lexicons/
"""

import html
import os
import re
import sqlite3
import subprocess
import sys
import time
import unicodedata

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AB_DIR = os.path.join(REPO_ROOT, "lexicons", "ABHL_ABGL")
SRC_DIR = os.path.join(REPO_ROOT, "lexicons", "lexicon_mapping_working")
TBESH_FILE = os.path.join(SRC_DIR, "000-TBESH - Translators Brief lexicon of Extended Strongs for Hebrew - STEPBible.org CC BY.txt")
MORPH_DB = "/home/eliran/biblemate/data/morphology.sqlite"
COMPILER_SCRIPT = os.path.join(REPO_ROOT, "scripts", "compile_abhl_abgl_lexicons.py")

_LEADING_ZERO_RE = re.compile(r"^([HG])0+(\d+)")
_FINAL_HEB = str.maketrans("ךםןףץ", "כמנפצ")
_HEB_VOWEL_RE = re.compile(r"[\u05B0-\u05BD\u05BF\u05C1\u05C2\u05C7]")
_HEB_CANTILLATION_RE = re.compile(r"[\u0591-\u05AF]")
_HEB_LEMMA_STRIP_RE = re.compile(r"[\u0591-\u05AF\u05BD\u05BF\u05C0\u05C3\u05C4\u05C5]")


def clean_heb_lemma(s: str) -> str:
    """Decompose Hebrew presentation forms (e.g. U+FB2A), strip cantillation/meteg/rafe, and normalize to NFC."""
    if not s:
        return ""
    decomposed = unicodedata.normalize("NFKD", s.strip())
    stripped = _HEB_LEMMA_STRIP_RE.sub("", decomposed)
    return unicodedata.normalize("NFC", stripped)


def norm_strong(code: str) -> str:
    return _LEADING_ZERO_RE.sub(r"\1\2", code.strip())


def heb_cons(s: str) -> str:
    return "".join(c for c in (s or "") if "\u05d0" <= c <= "\u05ea").translate(_FINAL_HEB)


def has_heb_vowels(s: str) -> bool:
    return bool(re.search(r"[\u05B0-\u05BB\u05C7]", s or ""))


# ============================================================================
# 1. Polytonic Greek -> SBL Transliteration + BibleMate Koine Pronunciation
# ============================================================================
_GRK_ROUGH = "\u0314"
_GRK_DIAER = "\u0308"
_GRK_IOTA_SUB = "\u0345"

_GRK_DIPH_TR = {
    "αι": "ai", "ει": "ei", "οι": "oi", "υι": "ui",
    "αυ": "au", "ευ": "eu", "ηυ": "ēu", "ου": "ou",
}
_GRK_DIPH_PR = {
    "αι": "e", "ει": "i", "οι": "i", "υι": "i",
    "αυ": "av", "ευ": "ev", "ηυ": "iv", "ου": "u",
}
_GRK_UNVOICED_NEXT = frozenset("πτκφθχσςξψ")
_GRK_TR_MAP = {
    "α": "a", "β": "b", "γ": "g", "δ": "d", "ε": "e", "ζ": "z", "η": "ē",
    "θ": "th", "ι": "i", "κ": "k", "λ": "l", "μ": "m", "ν": "n", "ξ": "x",
    "ο": "o", "π": "p", "ρ": "r", "σ": "s", "ς": "s", "τ": "t", "υ": "y",
    "φ": "ph", "χ": "ch", "ψ": "ps", "ω": "ō", "ϝ": "w", "ϛ": "st", "ϙ": "q", "ϡ": "sp",
}
_GRK_PR_MAP = {
    "α": "a", "β": "v", "γ": "ɣ", "δ": "ð", "ε": "e", "ζ": "z", "η": "iy",
    "θ": "θ", "ι": "i", "κ": "k", "λ": "l", "μ": "m", "ν": "n", "ξ": "ks",
    "ο": "o", "π": "p", "ρ": "r", "σ": "s", "ς": "s", "τ": "t", "υ": "y",
    "φ": "f", "χ": "ch", "ψ": "ps", "ω": "o", "ϝ": "w", "ϛ": "st", "ϙ": "k", "ϡ": "sp",
}


def _parse_grk_chars(word: str) -> list[dict]:
    """Split Greek word into list of base chars with diacritic flags."""
    nfd = unicodedata.normalize("NFD", unicodedata.normalize("NFKC", word))
    out = []
    for ch in nfd:
        if unicodedata.category(ch) == "Mn":
            if out:
                if ch == _GRK_ROUGH:
                    out[-1]["rough"] = True
                elif ch == _GRK_DIAER:
                    out[-1]["diaer"] = True
                elif ch == _GRK_IOTA_SUB:
                    out[-1]["iota_sub"] = True
        else:
            out.append({
                "ch": ch,
                "lo": ch.lower(),
                "upper": ch.isupper(),
                "rough": False,
                "diaer": False,
                "iota_sub": False,
            })
    return out


def transliterate_greek_word(word: str) -> tuple[str, str]:
    tokens = _parse_grk_chars(word)
    tr_out = []
    pr_out = []
    n = len(tokens)
    i = 0
    while i < n:
        t = tokens[i]
        lo = t["lo"]
        # Non-Greek punctuation/markers (e.g. numeral keraia ʹ or hyphen or space)
        if lo not in _GRK_TR_MAP:
            tr_out.append(t["ch"])
            pr_out.append(t["ch"])
            i += 1
            continue

        # Check diphthongs (when next char has no diaeresis)
        if i + 1 < n and not tokens[i + 1]["diaer"]:
            pair = lo + tokens[i + 1]["lo"]
            if pair in _GRK_DIPH_TR:
                tr_val = _GRK_DIPH_TR[pair]
                pr_val = _GRK_DIPH_PR[pair]
                # Voice assimilation for αυ/ευ/ηυ before unvoiced consonants
                if pair in ("αυ", "ευ", "ηυ") and i + 2 < n and tokens[i + 2]["lo"] in _GRK_UNVOICED_NEXT:
                    pr_val = pr_val[:-1] + "f"
                rough = t["rough"] or tokens[i + 1]["rough"]
                if rough:
                    tr_val = "h" + tr_val
                    pr_val = "h" + pr_val
                if t["upper"]:
                    tr_val = tr_val[0].upper() + tr_val[1:]
                tr_out.append(tr_val)
                pr_out.append(pr_val)
                i += 2
                continue

        # Gamma-nasals: γγ, γκ, γξ, γχ
        if lo == "γ" and i + 1 < n and tokens[i + 1]["lo"] in ("γ", "κ", "ξ", "χ"):
            tr_val = "N" if t["upper"] else "n"
            pr_val = "ng" if tokens[i + 1]["lo"] in ("κ", "χ", "ξ") else "ng"
            if tokens[i + 1]["lo"] == "γ":
                # γγ -> ng in both tr and pr
                tr_out.append("Ng" if t["upper"] else "ng")
                pr_out.append("ng")
                i += 2
                continue
            tr_out.append(tr_val)
            pr_out.append("ng" if tokens[i + 1]["lo"] == "χ" else "n")
            i += 1
            continue

        # Rough rho (ῥ)
        if lo == "ρ" and t["rough"]:
            tr_val = "Rh" if t["upper"] else "rh"
            pr_val = "r"
            tr_out.append(tr_val)
            pr_out.append(pr_val)
            i += 1
            continue

        tr_val = _GRK_TR_MAP[lo]
        pr_val = _GRK_PR_MAP[lo]
        if t["rough"]:
            tr_val = "h" + tr_val
            pr_val = "h" + pr_val
        if t["upper"]:
            tr_val = tr_val[0].upper() + tr_val[1:]
        tr_out.append(tr_val)
        pr_out.append(pr_val)
        i += 1

    return "".join(tr_out), "".join(pr_out)


def transliterate_greek(lexeme: str) -> tuple[str, str]:
    cleaned = re.sub(r"\s*\(\d+\)", "", (lexeme or "").strip()).strip()
    words = cleaned.split()
    trs, prs = [], []
    for w in words:
        t, p = transliterate_greek_word(w)
        trs.append(t)
        prs.append(p)
    return " ".join(trs), " ".join(prs)


# ============================================================================
# 2. Vocalized Hebrew/Aramaic -> SBL Transliteration + Phonetic Pronunciation
# ============================================================================
_HEB_DAGESH = "\u05BC"
_HEB_SHIN = "\u05C1"
_HEB_SIN = "\u05C2"

_HEB_VOWELS_TR = {
    "\u05B0": "ĕ",   # shewa (vocal)
    "\u05B1": "ĕ",   # hataf segol
    "\u05B2": "ă",   # hataf patach
    "\u05B3": "ŏ",   # hataf qamets
    "\u05B4": "i",   # hireq
    "\u05B5": "ē",   # tsere
    "\u05B6": "e",   # segol
    "\u05B7": "a",   # patach
    "\u05B8": "ā",   # qamets
    "\u05B9": "ō",   # holem
    "\u05BA": "ō",   # holem haser for vav
    "\u05BB": "u",   # qibbuts
    "\u05C7": "o",   # qamets qatan
}
_HEB_VOWELS_PR = {
    "\u05B0": "ᵊ",
    "\u05B1": "ᵉ",
    "\u05B2": "ᵃ",
    "\u05B3": "ᵒ",
    "\u05B4": "i",
    "\u05B5": "ē",
    "\u05B6": "e",
    "\u05B7": "a",
    "\u05B8": "ā",
    "\u05B9": "ō",
    "\u05BA": "ō",
    "\u05BB": "u",
    "\u05C7": "o",
}
_HEB_CONS_TR = {
    "א": "ʾ", "ב": "b", "ג": "g", "ד": "d", "ה": "h", "ו": "w", "ז": "z",
    "ח": "ḥ", "ט": "ṭ", "י": "y", "כ": "k", "ך": "k", "ל": "l", "מ": "m",
    "ם": "m", "נ": "n", "ן": "n", "ס": "s", "ע": "ʿ", "פ": "p", "ף": "p",
    "צ": "ṣ", "ץ": "ṣ", "ק": "q", "ר": "r", "ש": "š", "ת": "t",
}
_HEB_CONS_PR_SOFT = {
    "א": "ʔ", "ב": "v", "ג": "g", "ד": "d", "ה": "h", "ו": "w", "ז": "z",
    "ח": "ḥ", "ט": "ṭ", "י": "y", "כ": "ḵ", "ך": "ḵ", "ל": "l", "מ": "m",
    "ם": "m", "נ": "n", "ן": "n", "ס": "s", "ע": "ʕ", "פ": "f", "ף": "f",
    "צ": "ṣ", "ץ": "ṣ", "ק": "q", "ר": "r", "ש": "š", "ת": "ṯ",
}
_HEB_CONS_PR_HARD = {
    "ב": "b", "ג": "g", "ד": "d", "כ": "k", "ך": "k", "פ": "p", "ף": "p", "ת": "t",
}
_BEGADKEFAT = frozenset("בגדכךפףת")
_GUTTURALS = frozenset("אהחער")


def _parse_heb_clusters(word: str) -> list[dict]:
    clean = clean_heb_lemma(word)
    clusters = []
    for ch in clean:
        if "\u05d0" <= ch <= "\u05ea":
            clusters.append({
                "c": ch,
                "dagesh": False,
                "shin": False,
                "sin": False,
                "vowels": [],
            })
        elif ch == _HEB_DAGESH:
            if clusters:
                clusters[-1]["dagesh"] = True
        elif ch == _HEB_SHIN:
            if clusters:
                clusters[-1]["shin"] = True
        elif ch == _HEB_SIN:
            if clusters:
                clusters[-1]["sin"] = True
        elif ch in _HEB_VOWELS_TR:
            if clusters:
                clusters[-1]["vowels"].append(ch)
        elif ch in ("-", "־"):
            clusters.append({"c": "-", "dagesh": False, "shin": False, "sin": False, "vowels": []})
    return clusters


def transliterate_hebrew_word(word: str) -> tuple[str, str]:
    # Traditional Ketiv/Qere for Tetragrammaton
    if heb_cons(word) == "יהוה":
        return "YHWH", "ʾădōnāy"

    cl = _parse_heb_clusters(word)
    if not cl:
        return "", ""

    tr_out = []
    pr_out = []
    n = len(cl)
    i = 0
    prev_had_vowel = False
    prev_vowel_long = False

    while i < n:
        cur = cl[i]
        c = cur["c"]
        if c == "-":
            tr_out.append("-")
            pr_out.append("-")
            prev_had_vowel = False
            prev_vowel_long = False
            i += 1
            continue

        # Check mater lectionis: shureq (וּ with no vowel on ו, not word-initial unless וּ conj)
        if c == "ו" and cur["dagesh"] and not cur["vowels"]:
            if i == 0:
                tr_out.append("û")
                pr_out.append("û")
                prev_had_vowel = True
                prev_vowel_long = True
                i += 1
                continue
            elif not prev_had_vowel:
                tr_out.append("û")
                pr_out.append("û")
                prev_had_vowel = True
                prev_vowel_long = True
                i += 1
                continue

        # Check mater lectionis: holem-vav (וֹ or ֹו where ו has holem and prev consonant has no vowel)
        if c == "ו" and ("\u05B9" in cur["vowels"] or "\u05BA" in cur["vowels"]) and i > 0 and not prev_had_vowel:
            tr_out.append("ô")
            pr_out.append("ô")
            prev_had_vowel = True
            prev_vowel_long = True
            i += 1
            continue

        # Silent final mater ה (after ā, ē, e, ō without dagesh/mappiq)
        if c == "ה" and i == n - 1 and not cur["dagesh"] and not cur["vowels"] and prev_had_vowel:
            tr_out.append("h")
            # silent in pronunciation
            i += 1
            continue

        # Silent mater י after hireq (ִי -> î) or tsere/segol (ֵי/ֶי -> ê)
        if c == "י" and not cur["dagesh"] and not cur["vowels"] and i > 0 and prev_had_vowel:
            if tr_out and tr_out[-1] == "i":
                tr_out[-1] = "î"
                pr_out[-1] = "î"
                prev_vowel_long = True
                i += 1
                continue
            if tr_out and tr_out[-1] in ("ē", "e") and (i == n - 1 or not cl[i]["vowels"]):
                tr_out[-1] = "ê"
                pr_out[-1] = "ê"
                prev_vowel_long = True
                i += 1
                continue

        # Silent mater א (word-final or quiescent without vowel after vowel)
        if c == "א" and not cur["vowels"] and prev_had_vowel:
            tr_out.append("ʾ")
            i += 1
            continue

        # Consonant base
        if c == "ש":
            c_tr = "ś" if cur["sin"] else "š"
            c_pr = "ś" if cur["sin"] else "š"
        else:
            c_tr = _HEB_CONS_TR.get(c, "")
            if cur["dagesh"] and c in _HEB_CONS_PR_HARD:
                c_pr = _HEB_CONS_PR_HARD[c]
            else:
                c_pr = _HEB_CONS_PR_SOFT.get(c, "")

        # Dagesh forte (gemination) on medial consonant after a vowel
        is_geminate = cur["dagesh"] and i > 0 and prev_had_vowel and c not in _GUTTURALS
        if is_geminate:
            c_tr = c_tr + c_tr
            c_pr = c_pr + c_pr

        # Furtive patach: word-final חַ / עַ / הַּ after long non-a vowel
        is_furtive = (
            i == n - 1
            and cur["vowels"] == ["\u05B7"]
            and ((c in ("ח", "ע")) or (c == "ה" and cur["dagesh"]))
            and prev_had_vowel
            and tr_out
            and tr_out[-1] in ("î", "û", "ô", "ē", "ō", "i", "u")
        )
        if is_furtive:
            tr_out.append("a" + c_tr)
            pr_out.append("a" + c_pr)
            prev_had_vowel = False
            prev_vowel_long = False
            i += 1
            continue

        tr_out.append(c_tr)
        pr_out.append(c_pr)

        # Process vowels on this consonant
        if not cur["vowels"]:
            prev_had_vowel = False
            prev_vowel_long = False
        else:
            emitted_v = False
            for v in cur["vowels"]:
                if v == "\u05B0":  # shewa: vocal at word-start (incl. 1-letter proclitics), after geminate, or after long vowel; silent at word-end of multi-letter words
                    if i == n - 1 and n > 1:
                        continue
                    is_vocal = (i == 0) or is_geminate or prev_vowel_long or (
                        i > 0 and cl[i - 1]["vowels"] == ["\u05B0"]
                    )
                    if is_vocal:
                        tr_out.append("ĕ")
                        pr_out.append("ᵊ")
                        emitted_v = True
                        prev_vowel_long = False
                else:
                    tr_out.append(_HEB_VOWELS_TR[v])
                    pr_out.append(_HEB_VOWELS_PR[v])
                    emitted_v = True
                    prev_vowel_long = v in ("\u05B5", "\u05B8", "\u05B9", "\u05BA")
            prev_had_vowel = emitted_v
        i += 1

    return "".join(tr_out), "".join(pr_out)


def transliterate_hebrew(vocalized_lemma: str) -> tuple[str, str]:
    words = (vocalized_lemma or "").strip().split()
    trs, prs = [], []
    for w in words:
        t, p = transliterate_hebrew_word(w)
        trs.append(t)
        prs.append(p)
    return " ".join(trs), " ".join(prs)


def load_tbesh_vocalized() -> dict[str, str]:
    """Load eStrong -> vocalized Hebrew/Aramaic citation lemma from 000-TBESH."""
    out = {}
    with open(TBESH_FILE, encoding="utf-8") as f:
        for line in f:
            if not line.startswith("H"):
                continue
            p = line.rstrip("\n").split("\t")
            if len(p) >= 4:
                es = norm_strong(p[0])
                raw = p[3].strip().split(",")[0].split("=")[0].strip()
                raw = re.sub(r"\s*\([^)]*\)", "", raw).strip()
                if raw and has_heb_vowels(raw):
                    out[es] = raw
    return out


def load_fallback_vocalized_verbs() -> dict[str, str]:
    """For any unvocalized verbal root missing from TBESH, get best attested Qal/Peal 3ms form from morphology.sqlite."""
    conn = sqlite3.connect(f"file:{MORPH_DB}?mode=ro", uri=True)
    rows = conn.execute(
        "SELECT Lexeme, Word, MorphologyCode, COUNT(*) as c "
        "FROM morphology WHERE Book <= 39 AND MorphologyCode LIKE 'verb.%' "
        "GROUP BY Lexeme, Word, MorphologyCode ORDER BY c DESC"
    ).fetchall()
    conn.close()
    best = {}
    for lex, word, mc, _cnt in rows:
        if has_heb_vowels(lex):
            continue
        clean_w = _HEB_CANTILLATION_RE.sub("", word or "").strip()
        if not has_heb_vowels(clean_w):
            continue
        # Prefer qal.perf.p3.m.sg or peal.perf.p3.m.sg matching exact consonant count
        is_3ms = "perf.p3.m.sg" in (mc or "") and ("qal" in (mc or "") or "peal" in (mc or ""))
        same_cons = heb_cons(clean_w) == heb_cons(lex)
        score = (3 if is_3ms and same_cons else (2 if same_cons else (1 if is_3ms else 0)), -len(clean_w))
        if lex not in best or score > best[lex][0]:
            best[lex] = (score, clean_w)
    return {k: v[1] for k, v in best.items()}


def update_header_tr_pr(content: str, tr: str, pr: str) -> str:
    """Replace the (<i>...</i> / ...) transliteration/pronunciation in the first <p> header."""
    tr_esc = html.escape(tr)
    pr_esc = html.escape(pr)
    # Match (<heb>...</heb> or <grk>...</grk>)</b> (<i>...</i> / ...)+ up to space-emdash
    new_c, n = re.subn(
        r"(</(?:heb|grk)></b>)\s*\(<i>[^<]*</i>\s*/\s*[^—]*?\)+(?=\s*—)",
        rf"\1 (<i>{tr_esc}</i> / {pr_esc})",
        content,
        count=1,
    )
    if n == 0:
        # Also handle case where only (<i>...</i>) existed without / ...
        new_c, n = re.subn(
            r"(</(?:heb|grk)></b>)\s*\(<i>[^<]*</i>\)",
            rf"\1 (<i>{tr_esc}</i> / {pr_esc})",
            content,
            count=1,
        )
    if n == 0:
        # If no parenthetical transliteration existed yet, insert right after </heb></b> or </grk></b>
        new_c = re.sub(
            r"(</(?:heb|grk)></b>)",
            rf"\1 (<i>{tr_esc}</i> / {pr_esc})",
            content,
            count=1,
        )
    return new_c


def process_abhl():
    tbesh_voc = load_tbesh_vocalized()
    verb_fb = load_fallback_vocalized_verbs()

    tsv_path = os.path.join(AB_DIR, "ABHL.tsv")
    tmp_path = tsv_path + ".tmp"
    out_tr_path = os.path.join(AB_DIR, "transliteration_ABHL.tsv")

    total = 0
    vocalized_from_tbesh = 0
    vocalized_from_fb = 0

    with open(tsv_path, encoding="utf-8") as fin, \
         open(tmp_path, "w", encoding="utf-8") as fout, \
         open(out_tr_path, "w", encoding="utf-8") as ftr:
        fout.write(fin.readline())
        ftr.write("ABHL\teStrong\tlexeme\tvocalized_lemma\ttransliteration\tpronunciation\n")
        for line in fin:
            line = line.rstrip("\r\n")
            if not line:
                continue
            cols = line.split("\t")
            if len(cols) < 4:
                fout.write(line + "\n")
                continue
            total += 1
            eid, es_raw, lex, content = cols[0], cols[1], cols[2], cols[3]
            lex_clean = clean_heb_lemma(lex)
            voc = lex_clean
            if not has_heb_vowels(lex_clean):
                # Resolve vocalized citation form from 000-TBESH (verify consonant match)
                lex_c = heb_cons(lex_clean)
                found = None
                for tok in es_raw.split(","):
                    es = norm_strong(tok)
                    cand = tbesh_voc.get(es)
                    if cand and (heb_cons(cand) == lex_c or lex_c in heb_cons(cand)):
                        found = cand
                        break
                if found:
                    voc = clean_heb_lemma(found)
                    vocalized_from_tbesh += 1
                elif lex in verb_fb:
                    voc = clean_heb_lemma(verb_fb[lex])
                    vocalized_from_fb += 1

            tr, pr = transliterate_hebrew(voc)
            ftr.write(f"{eid}\t{es_raw}\t{lex_clean}\t{voc}\t{tr}\t{pr}\n")
            # Normalize headword inside first <p><b><heb>...</heb></b> too
            new_content = re.sub(
                r"^(<p><b><heb>)[^<]*(</heb></b>)",
                rf"\1{html.escape(lex_clean)}\2",
                content,
                count=1,
            )
            new_content = update_header_tr_pr(new_content, tr, pr)
            fout.write(f"{eid}\t{es_raw}\t{lex_clean}\t{new_content}\n")

    os.replace(tmp_path, tsv_path)
    print(
        f"ABHL transliteration done: {total:,} entries "
        f"(unvocalized roots resolved: TBESH={vocalized_from_tbesh:,}, corpus_3ms={vocalized_from_fb:,})"
    )


def process_abgl():
    tsv_path = os.path.join(AB_DIR, "ABGL.tsv")
    tmp_path = tsv_path + ".tmp"
    out_tr_path = os.path.join(AB_DIR, "transliteration_ABGL.tsv")

    total = 0
    with open(tsv_path, encoding="utf-8") as fin, \
         open(tmp_path, "w", encoding="utf-8") as fout, \
         open(out_tr_path, "w", encoding="utf-8") as ftr:
        fout.write(fin.readline())
        ftr.write("ABGL\teStrong\tlexeme\ttransliteration\tpronunciation\n")
        for line in fin:
            line = line.rstrip("\r\n")
            if not line:
                continue
            cols = line.split("\t")
            if len(cols) < 4:
                fout.write(line + "\n")
                continue
            total += 1
            eid, es_raw, lex, content = cols[0], cols[1], cols[2], cols[3]
            lex_clean = re.sub(r"\s*\(\d+\)", "", lex.strip()).strip()
            tr, pr = transliterate_greek(lex_clean)
            ftr.write(f"{eid}\t{es_raw}\t{lex_clean}\t{tr}\t{pr}\n")
            new_content = re.sub(
                r"^(<p><b><grk>)[^<]*(</grk></b>)",
                rf"\1{html.escape(lex_clean)}\2",
                content,
                count=1,
            )
            new_content = update_header_tr_pr(new_content, tr, pr)
            fout.write(f"{eid}\t{es_raw}\t{lex_clean}\t{new_content}\n")

    os.replace(tmp_path, tsv_path)
    print(f"ABGL transliteration done: {total:,} entries")


def main():
    t0 = time.time()
    process_abhl()
    process_abgl()
    print(f"Generated datasets & updated TSV headers in {time.time() - t0:.2f}s. Recompiling .lexicon DBs...")
    subprocess.run([sys.executable, COMPILER_SCRIPT], check=True)


if __name__ == "__main__":
    main()
