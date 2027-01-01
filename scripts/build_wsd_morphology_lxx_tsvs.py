#!/usr/bin/env python3
"""Build morphologyLXX_refined.tsv and morphologyLXX_tc.tsv in
lexicons/ABHL_ABGL/ from latest_morphology/morphologyLXX.sqlite (read-only),
aligned with the v2 Stem- & Voice-Aware WSD pipeline in
scripts/build_wsd_morphology_tsvs.py.

Adds four columns to each output TSV:
  - GlossContextSpecificConcise     (1–3 word EN / 1–4 char TC concise gloss)
  - GlossContextSpecific            (concise canonical gloss, no sense-number prefix;
                                     falls back to lemma Core Meaning / 核心詞義 when empty)
  - GlossContextSpecificSenseTag    (brief sense tag from ABGL / ABGL-TC Lexical Analysis,
                                     e.g. "II.1: To desire, choose, or intend" or "Core")
  - TranslationContextualSense      (cleaned contextual sense: exact norm_sense_phrase()
                                     for EN; conservative boundary trimming for TC)

Inputs (strictly read-only):
  - latest_morphology/morphologyLXX.sqlite (623,693 rows)
  - lexicons/ABHL_ABGL/mapping_ABGL_LXX.tsv (WordID -> ABGL)
  - lexicons/ABHL_ABGL/ABGL.tsv, ABGL-TC.tsv

Outputs:
  - lexicons/ABHL_ABGL/morphologyLXX_refined.tsv
  - lexicons/ABHL_ABGL/morphologyLXX_tc.tsv
"""

import os
import re
import sqlite3
import sys
from collections import Counter

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))

import build_wsd_morphology_tsvs as base  # noqa: E402

AB_DIR = os.path.join(REPO_ROOT, "lexicons", "ABHL_ABGL")
LXX_DB = os.path.join(REPO_ROOT, "latest_morphology", "morphologyLXX.sqlite")
MAP_LXX = os.path.join(AB_DIR, "mapping_ABGL_LXX.tsv")

OUT_EN = os.path.join(AB_DIR, "morphologyLXX_refined.tsv")
OUT_TC = os.path.join(AB_DIR, "morphologyLXX_tc.tsv")

# ---------------------------------------------------------------------------
# Extend book maps for LXX deuterocanonical & alternative book abbreviations
# so explicit verse citations inside ABGL.tsv / ABGL-TC.tsv match accurately
# ---------------------------------------------------------------------------
base.BOOK_MAP_EN.update({
    "1Kgdms": 9, "2Kgdms": 10, "3Kgdms": 11, "4Kgdms": 12,
    "JoshA": 6, "JoshB": 6, "JudgA": 7, "JudgB": 7,
    "Qoh": 21, "Cant": 22, "DanTh": 27,
    "Bar": 70, "Bel": 73, "BelTh": 73, "Sus": 75, "SusTh": 75,
    "1Esdr": 77, "2Esdr": 15, "EpJer": 79, "Jdt": 80,
    "1Macc": 81, "2Macc": 82, "3Macc": 83, "4Macc": 84,
    "1Mac": 81, "2Mac": 82, "3Mac": 83, "4Mac": 84,
    "Sir": 87, "Tob": 88, "TobBA": 88, "TobS": 88,
    "Wis": 89, "PsSol": 90, "Od": 91,
})

base.BOOK_MAP_TC.update({
    "巴錄書": 70, "巴": 70,
    "彼勒與大龍": 73, "彼勒": 73,
    "蘇珊娜": 75, "蘇": 75,
    "以斯拉一書": 77, "以斯得拉一書": 77,
    "以斯拉二書": 15, "以斯得拉二書": 15,
    "耶利米書信": 79,
    "猶滴傳": 80, "猶滴": 80,
    "馬加比一書": 81, "瑪加伯上": 81, "加一": 81,
    "馬加比二書": 82, "瑪加伯下": 82, "加二": 82,
    "馬加比三書": 83, "加三": 83,
    "馬加比四書": 84, "加四": 84,
    "便西拉智訓": 87, "德訓篇": 87, "西拉": 87,
    "多比傳": 88, "多比特傳": 88, "多比": 88,
    "智慧書": 89, "所羅門智慧書": 89, "智": 89,
    "所羅門詩篇": 90, "所詩": 90,
    "頌歌": 91,
})

# Rebuild regexes in base module with extended LXX book names
base._EN_REF_RE = re.compile(
    r"\b(" + "|".join(sorted(base.BOOK_MAP_EN.keys(), key=len, reverse=True)) + r")\s+(\d+):(\d+)(?:[–-](\d+))?"
)
base._TC_REF_RE = re.compile(
    r"(" + "|".join(sorted(base.BOOK_MAP_TC.keys(), key=len, reverse=True)) + r")\s*(\d+):(\d+)(?:[–-](\d+))?"
)


def extract_lxx_voice(mc: str, morph: str) -> str:
    """Extract normalized Greek verb voice ('active'|'middle'|'passive'|'mp'|'')."""
    if not mc or not mc.startswith("V."):
        return ""
    if morph:
        parts = morph.split(",")
        if len(parts) >= 2:
            vl = parts[1].lower()
            if "middle" in vl and "passive" in vl:
                return "mp"
            if "passive" in vl:
                return "passive"
            if "middle" in vl:
                return "middle"
            if "active" in vl:
                return "active"
    # Fallback to MorphologyCode position: V.<tense><voice>...
    code = mc.split(".", 1)[1] if "." in mc else ""
    if len(code) >= 2:
        vch = code[1]
        if vch == "A":
            return "active"
        if vch == "M":
            return "middle"
        if vch == "P":
            return "passive"
        if vch in ("E", "D", "O"):
            return "mp"
    return ""


def load_lxx_map() -> dict:
    out = {}
    with open(MAP_LXX, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 7:
                out[int(p[0])] = p[6].strip()
    return out


def main():
    print(f"Loading mapping_ABGL_LXX.tsv...")
    lxx_map = load_lxx_map()
    print(f"  Loaded {len(lxx_map):,} LXX WordID -> ABGL mappings")

    print("Parsing ABGL.tsv (EN)...")
    lex_en = base.parse_lexicon(os.path.join(AB_DIR, "ABGL.tsv"), is_tc=False)
    multi_en = sum(1 for v in lex_en.values() if len(v["senses"]) >= 2)
    voice_en = sum(1 for v in lex_en.values() for s in v["senses"] if s["voices"])
    print(f"  Loaded {len(lex_en):,} EN Greek lemmas ({multi_en:,} multi-sense, {voice_en:,} voice-tagged senses)")

    print("Parsing ABGL-TC.tsv (TC)...")
    lex_tc = base.parse_lexicon(os.path.join(AB_DIR, "ABGL-TC.tsv"), is_tc=True)
    multi_tc = sum(1 for v in lex_tc.values() if len(v["senses"]) >= 2)
    voice_tc = sum(1 for v in lex_tc.values() for s in v["senses"] if s["voices"])
    print(f"  Loaded {len(lex_tc):,} TC Greek lemmas ({multi_tc:,} multi-sense, {voice_tc:,} voice-tagged senses)")

    print(f"Reading {LXX_DB} (read-only) and writing both TSVs...")
    conn = sqlite3.connect(f"file:{LXX_DB}?mode=ro", uri=True)
    cur = conn.execute(
        "SELECT WordID, Book, Chapter, Verse, MorphologyCode, Morphology, "
        "RefinedTranslation, TranslationChinese, InterlinearChinese "
        "FROM morphology ORDER BY WordID"
    )

    stats_en = Counter()
    stats_tc = Counter()

    with open(OUT_EN, "w", encoding="utf-8") as fen, open(OUT_TC, "w", encoding="utf-8") as ftc:
        fen.write(
            "wordid\tbook\tchapter\tverse\trefined_translation\t"
            "GlossContextSpecificConcise\tGlossContextSpecific\t"
            "GlossContextSpecificSenseTag\tTranslationContextualSense\n"
        )
        ftc.write(
            "wordid\tbook\tchapter\tverse\tTranslationChinese\tInterlinearChinese\t"
            "GlossContextSpecificConcise\tGlossContextSpecific\t"
            "GlossContextSpecificSenseTag\tTranslationContextualSense\n"
        )

        for wid, b, c, v, mc, morph, ref_en, tr_tc, int_tc in cur:
            tr_en_s = (ref_en or "").strip()
            tr_tc_s = (tr_tc or "").strip()
            int_tc_s = (int_tc or "").strip()

            aid = lxx_map.get(wid, "")
            voice = extract_lxx_voice(mc or "", morph or "")
            bcv = (b, c, v)

            # EN
            info_en = lex_en.get(aid)
            core_en = info_en["core"] if info_en else ""
            ns_en = base.norm_sense_phrase_en(tr_en_s)
            gloss_en, tag_en = base.disambiguate_en(info_en, ns_en, tr_en_s, bcv, "", voice)
            concise_en = base.make_concise_gloss_en(gloss_en, core_en, ns_en)
            stats_en["total"] += 1
            if not ns_en:
                stats_en["empty_tr_fallback"] += 1
            elif tag_en == "Core":
                stats_en["core_fallback"] += 1
            else:
                stats_en["sense_matched"] += 1

            fen.write(
                f"{wid}\t{b}\t{c}\t{v}\t{base.sanitize_cell(tr_en_s)}\t"
                f"{base.sanitize_cell(concise_en)}\t{base.sanitize_cell(gloss_en)}\t"
                f"{base.sanitize_cell(tag_en)}\t{base.sanitize_cell(ns_en)}\n"
            )

            # TC
            info_tc = lex_tc.get(aid)
            core_tc = info_tc["core"] if info_tc else ""
            ns_tc = base.norm_sense_phrase_tc(tr_tc_s)
            gloss_tc, tag_tc = base.disambiguate_tc(info_tc, ns_tc, tr_tc_s, bcv, "", voice)
            concise_tc = base.make_concise_gloss_tc(gloss_tc, core_tc, ns_tc)
            stats_tc["total"] += 1
            if not ns_tc:
                stats_tc["empty_tr_fallback"] += 1
            elif tag_tc == "核心詞義":
                stats_tc["core_fallback"] += 1
            else:
                stats_tc["sense_matched"] += 1

            ftc.write(
                f"{wid}\t{b}\t{c}\t{v}\t{base.sanitize_cell(tr_tc_s)}\t{base.sanitize_cell(int_tc_s)}\t"
                f"{base.sanitize_cell(concise_tc)}\t{base.sanitize_cell(gloss_tc)}\t"
                f"{base.sanitize_cell(tag_tc)}\t{base.sanitize_cell(ns_tc)}\n"
            )

    conn.close()
    print(f"Wrote {OUT_EN}: {dict(stats_en)}")
    print(f"Wrote {OUT_TC}: {dict(stats_tc)}")


if __name__ == "__main__":
    main()
