#!/usr/bin/env python3
"""Build ABHL.tsv (AccordBible Hebrew Lexicon) and mapping_ABHL.tsv
in lexicons/ABHL_ABGL/ using audited full_audits/morphology.tsv + morphology.sqlite (read-only).

Scholarly-grade, 100% original, corpus-grounded entries in clean multi-section BibleMate native HTML:
- Full Binyan (Stem) x Conjugation paradigm analysis (capturing verbs + substantivized participles)
- Full Number & State paradigm analysis for nouns/adjectives
- Properly indented multi-line Semantic Outline (CC-BY TBESH sense tree, never smashed into 1 paragraph)
- Corpus-computed syntactic collocations & recurring phrases with clickable verse references
- Genre-diverse representative verse citations across Pentateuch, Historical, Poetry/Wisdom, Prophets
- Top books distribution, cognate root family links, curated theological notes, and interactive cross-refs.
"""
import html
import os
import re
import sqlite3
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, "/home/eliran/.gemini/antigravity/brain/c1e5e9b6-321f-45ab-809c-711ae425b8b6/scratch")
from scholarly_notes_heb import HEB_SCHOLARLY_NOTES

AUD_MORPH = "/home/eliran/dev/biblematedata-data-custom/lexicons/full_audits/morphology.tsv"
MORPH_DB = "/home/eliran/biblemate/data/morphology.sqlite"
TBESH_FILE = "/home/eliran/dev/biblematedata-data-custom/lexicons/lexicon_mapping_working/000-TBESH - Translators Brief lexicon of Extended Strongs for Hebrew - STEPBible.org CC BY.txt"
OUT_DIR = "/home/eliran/dev/biblematedata-data-custom/lexicons/ABHL_ABGL"

BOOK_NAMES = {
    1: "Gen", 2: "Exod", 3: "Lev", 4: "Num", 5: "Deut", 6: "Josh", 7: "Judg", 8: "Ruth",
    9: "1Sam", 10: "2Sam", 11: "1Kgs", 12: "2Kgs", 13: "1Chr", 14: "2Chr", 15: "Ezra", 16: "Neh",
    17: "Esth", 18: "Job", 19: "Ps", 20: "Prov", 21: "Eccl", 22: "Song", 23: "Isa", 24: "Jer",
    25: "Lam", 26: "Ezek", 27: "Dan", 28: "Hos", 29: "Joel", 30: "Amos", 31: "Obad", 32: "Jonah",
    33: "Mic", 34: "Nah", 35: "Hab", 36: "Zeph", 37: "Hag", 38: "Zech", 39: "Mal",
}

STEM_INFO = {
    "qal": ("Qal", "simple active/stative"),
    "nif": ("Niphal", "passive, middle, or reflexive"),
    "piel": ("Piel", "intensive, factitive, or denominative"),
    "pual": ("Pual", "passive of Piel"),
    "hif": ("Hiphil", "causative active"),
    "hof": ("Hophal", "causative passive"),
    "hit": ("Hithpael", "reflexive, reciprocal, or iterative"),
    "htpo": ("Hithpolel", "reflexive/iterative"),
    "poel": ("Poel", "intensive active"),
    "poal": ("Poal", "intensive passive"),
    "hotp": ("Hothpaal", "passive reflexive"),
    "peal": ("Peal", "Aramaic simple active/stative"),
    "peil": ("Peil", "Aramaic simple passive"),
    "pael": ("Pael", "Aramaic intensive/factitive"),
    "haf": ("Haphel", "Aramaic causative active"),
    "afel": ("Aphel", "Aramaic causative active"),
    "htpe": ("Hithpeel", "Aramaic passive/reflexive of Peal"),
    "htpa": ("Hithpaal", "Aramaic passive/reflexive of Pael"),
    "shaf": ("Shaphel", "Aramaic causative"),
    "hsht": ("Hishtaphel", "reflexive/causative"),
    "nit": ("Nithpael", "passive/reflexive"),
}

CONJ_NAMES = {
    "perf": "Perfect (Qatal)",
    "impf": "Imperfect (Yiqtol)",
    "wayq": "Wayyiqtol (Narrative)",
    "impv": "Imperative",
    "infc": "Infinitive Construct",
    "infa": "Infinitive Absolute",
    "ptca": "Active Participle",
    "ptcp": "Passive Participle",
}

POS_NAMES = {
    "verb": "Verb", "subs": "Noun", "nmpr": "Proper Noun", "adjv": "Adjective",
    "advb": "Adverb", "prep": "Preposition", "conj": "Conjunction", "art": "Definite Article",
    "prps": "Personal Pronoun", "prde": "Demonstrative Pronoun", "prin": "Interrogative Pronoun",
    "inrg": "Interrogative Particle", "intj": "Interjection", "nega": "Negative Particle",
}

_FINAL_HEB = str.maketrans("ךםןףץ", "כמנפצ")
_LEADING_ZERO_RE = re.compile(r"^H0+(\d+)")
_TAG_RE = re.compile(r"<[^>]+>")
_STOP_LEX = {"וְ", "הַ", "לְ", "בְּ", "כְּ", "מִן", "אֵת", "אֲשֶׁר", "כִּי", "לֹא"}


def is_aramaic(b: int, c: int, v: int) -> bool:
    if b == 24 and c == 10 and v == 11:
        return True
    if b == 27 and ((c == 2 and v >= 5) or (3 <= c <= 7)):
        return True
    if b == 15 and ((c == 4 and v >= 8) or c == 5 or (c == 6 and v <= 18)):
        return True
    if b == 15 and c == 7 and 12 <= v <= 26:
        return True
    return False


def cons_root(s: str) -> str:
    return "".join(c for c in s if "\u05d0" <= c <= "\u05ea").translate(_FINAL_HEB)


def ot_section(b: int) -> str:
    if 1 <= b <= 5:
        return "Pentateuch"
    if 6 <= b <= 17:
        return "Historical Books"
    if 18 <= b <= 22:
        return "Poetry & Wisdom"
    if 23 <= b <= 27:
        return "Major Prophets"
    return "Minor Prophets"


def clean_gloss(g: str) -> str:
    g = (g or "").strip()
    g = re.sub(r"\[[^\]]*\]\+?", "", g).strip(" ,;:+/-")
    g = re.sub(r"\s+", " ", g)
    return g


def format_ref(b: int, c: int, v: int) -> str:
    bn = BOOK_NAMES.get(b, f"Bk{b}")
    return f'<ref onclick="bcv({b},{c},{v})">{bn} {c}:{v}</ref>'


def pick_diverse_refs(refs_list: list[tuple[int, int, int]], limit: int = 6) -> list[tuple[int, int, int]]:
    """Select representative refs spread across distinct books instead of clustering in Genesis."""
    picked = []
    seen_books = set()
    for r in refs_list:
        if r[0] not in seen_books:
            picked.append(r)
            seen_books.add(r[0])
            if len(picked) >= limit:
                return picked
    for r in refs_list:
        if r not in picked:
            picked.append(r)
            if len(picked) >= limit:
                return picked
    return picked


def format_tbesh_outline(raw_meaning: str) -> str:
    """Convert CC-BY TBESH meaning field into a clean, indented multi-line HTML outline (never 1 paragraph)."""
    if not raw_meaning:
        return ""
    # Split on <br> / <BR />
    lines = re.split(r"<br\s*/?>", raw_meaning, flags=re.IGNORECASE)
    formatted = []
    for ln in lines:
        txt = _TAG_RE.sub("", ln).strip()
        if not txt or txt.startswith("Also means:") or txt.startswith("Aramaic of"):
            continue
        # Remove leading ": " noise
        txt = re.sub(r"^:\s*", "", txt)
        if not txt:
            continue
        m = re.match(r"^(\d+[a-z]?\d?[a-z]?\))\s*(.*)$", txt)
        if m:
            num, body = m.group(1), m.group(2)
            # Determine indentation depth from marker length: 1) -> 0, 1a) -> 1, 1a1) -> 2, 1a1a) -> 3
            depth = max(0, len(num) - 2)
            indent = "&nbsp;&nbsp;&nbsp;&nbsp;" * depth
            formatted.append(f"{indent}<b>{html.escape(num)}</b> {html.escape(body)}")
        else:
            formatted.append(html.escape(txt))
    if not formatted:
        return ""
    return "<br>".join(formatted)


def load_tbesh() -> dict[str, tuple[str, str, str]]:
    """Load primary CC-BY morph, gloss, and structured outline from 000-TBESH."""
    out = {}
    with open(TBESH_FILE, encoding="utf-8") as f:
        for line in f:
            if not line.startswith("H"):
                continue
            p = line.rstrip("\n").split("\t")
            if len(p) >= 7:
                es = _LEADING_ZERO_RE.sub(r"H\1", p[0].strip())
                if es not in out:
                    meaning = p[7] if len(p) > 7 else ""
                    out[es] = (p[5].strip(), p[6].strip(), format_tbesh_outline(meaning))
    return out


def main():
    t0 = time.time()
    tbesh = load_tbesh()

    # 1. Load audited OT rows
    audited = {}
    ot_order = []
    with open(AUD_MORPH, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            b = int(p[1])
            if b > 39:
                continue
            wid = int(p[0])
            audited[wid] = (b, int(p[2]), int(p[3]), p[4], p[5], p[6], p[7], p[8], p[11])
            ot_order.append(wid)

    # 2. Load full metadata + ClauseID from morphology.sqlite (read-only)
    conn = sqlite3.connect(f"file:{MORPH_DB}?mode=ro", uri=True)
    meta = {}
    for row in conn.execute(
        "SELECT WordID, ClauseID, MorphologyCode, Transliteration, Pronunciation, Interlinear, Translation, Gloss "
        "FROM morphology WHERE Book <= 39"
    ):
        meta[row[0]] = row[1:]
    conn.close()

    # 3. Group OT rows into canonical ABHL entries + compute clause-level collocations
    entries = {}
    row_to_key = {}
    clause_tokens = defaultdict(list)  # ClauseID -> [(key, fw, lex, gloss, bcv)]

    for wid in ot_order:
        b, c, v, fw, lex, bdbe, chalot, halot, es = audited[wid]
        cid, mc, translit, pron, inter, trans, gloss = meta.get(wid, (0, "", "", "", "", "", ""))
        aram = is_aramaic(b, c, v)
        key = (aram, es if es else f"LEX:{lex}")
        row_to_key[wid] = key

        ent = entries.get(key)
        if ent is None:
            ent = {
                "aram": aram,
                "es": es,
                "lex_cnt": Counter(),
                "translit_cnt": Counter(),
                "pron_cnt": Counter(),
                "pos_cnt": Counter(),
                "forms_cnt": Counter(),
                "gloss_cnt": Counter(),
                "section_cnt": Counter(),
                "book_cnt": Counter(),
                "stem_cnt": Counter(),
                "stem_conj_cnt": defaultdict(Counter),
                "stem_conj_forms": defaultdict(lambda: defaultdict(Counter)),
                "stem_conj_gloss": defaultdict(lambda: defaultdict(Counter)),
                "stem_conj_refs": defaultdict(lambda: defaultdict(list)),
                "state_cnt": Counter(),
                "state_forms": defaultdict(Counter),
                "state_refs": defaultdict(list),
                "sample_refs": [],
                "colloc_cnt": Counter(),
                "colloc_refs": defaultdict(list),
                "bdbe": set(),
                "chalot": set(),
                "halot": set(),
                "count": 0,
            }
            entries[key] = ent

        ent["count"] += 1
        ent["lex_cnt"][lex] += 1
        if translit:
            ent["translit_cnt"][translit] += 1
        if pron:
            ent["pron_cnt"][pron] += 1
        if fw:
            ent["forms_cnt"][fw] += 1
        ent["book_cnt"][b] += 1
        ent["section_cnt"][ot_section(b)] += 1

        cg = clean_gloss(gloss) or clean_gloss(inter)
        if cg:
            ent["gloss_cnt"][cg.lower()] += 1

        mc_parts = (mc or "").split(".")
        pos = mc_parts[0] if mc_parts else ""
        if pos:
            ent["pos_cnt"][pos] += 1

        bcv = (b, c, v)
        if len(ent["sample_refs"]) < 30:
            ent["sample_refs"].append(bcv)

        # Capture ALL verbal stems (including substantivized participles tagged subs.piel.ptca, adjv.qal.ptca, etc.!)
        if len(mc_parts) >= 2 and mc_parts[1] in STEM_INFO:
            stem = mc_parts[1]
            conj = mc_parts[2] if len(mc_parts) >= 3 and mc_parts[2] in CONJ_NAMES else "other"
            if pos in ("subs", "adjv") and conj in ("ptca", "ptcp"):
                conj_label = f"Substantivized {CONJ_NAMES[conj]}"
            else:
                conj_label = CONJ_NAMES.get(conj, "Other Form")
            ent["stem_cnt"][stem] += 1
            ent["stem_conj_cnt"][stem][conj_label] += 1
            if fw:
                ent["stem_conj_forms"][stem][conj_label][fw] += 1
            if cg:
                ent["stem_conj_gloss"][stem][conj_label][cg.lower()] += 1
            if len(ent["stem_conj_refs"][stem][conj_label]) < 20:
                ent["stem_conj_refs"][stem][conj_label].append(bcv)
        elif pos in ("subs", "adjv"):
            st_key = "Construct" if "c" in mc_parts else ("With Pronominal Suffix" if "prs" in mc_parts else "Absolute")
            if "pl" in mc_parts:
                st_key += " Plural"
            elif "du" in mc_parts:
                st_key += " Dual"
            else:
                st_key += " Singular"
            ent["state_cnt"][st_key] += 1
            if fw:
                ent["state_forms"][st_key][fw] += 1
            if len(ent["state_refs"][st_key]) < 20:
                ent["state_refs"][st_key].append(bcv)

        for x in (bdbe or "").split(","):
            if x.strip():
                ent["bdbe"].add(x.strip())
        for x in (chalot or "").split(","):
            if x.strip():
                ent["chalot"].add(x.strip())
        for x in (halot or "").split(","):
            if x.strip():
                ent["halot"].add(x.strip())

        if cid and lex not in _STOP_LEX and pos in ("verb", "subs", "nmpr", "adjv"):
            clause_tokens[cid].append((key, fw, lex, cg, bcv))

    # Extract meaningful corpus-wide collocations (adjacent content words in the same clause)
    for cid, toks in clause_tokens.items():
        if len(toks) < 2 or len(toks) > 25:
            continue
        for i in range(len(toks) - 1):
            k1, fw1, l1, g1, bcv = toks[i]
            k2, fw2, l2, g2, _ = toks[i + 1]
            if k1 == k2:
                continue
            phrase_heb = f"{l1} + {l2}"
            phrase_en = f"{g1} + {g2}" if (g1 and g2) else ""
            entries[k1]["colloc_cnt"][(phrase_heb, phrase_en)] += 1
            if len(entries[k1]["colloc_refs"][(phrase_heb, phrase_en)]) < 5:
                entries[k1]["colloc_refs"][(phrase_heb, phrase_en)].append(bcv)

    # 4. Sort canonically
    sorted_keys = sorted(
        entries.keys(),
        key=lambda k: (
            cons_root(entries[k]["lex_cnt"].most_common(1)[0][0]),
            entries[k]["lex_cnt"].most_common(1)[0][0],
            1 if k[0] else 0,
            k[1],
        ),
    )

    key_to_id = {}
    root_to_ids = defaultdict(list)
    for idx, k in enumerate(sorted_keys, start=1):
        aid = f"ABHL{idx}"
        key_to_id[k] = aid
        head = entries[k]["lex_cnt"].most_common(1)[0][0]
        r = cons_root(head)
        if len(r) >= 2:
            root_to_ids[r].append((aid, head, entries[k]["count"]))

    # 5. Build ABHL.tsv with rich, scannable, multi-section BibleMate HTML
    os.makedirs(OUT_DIR, exist_ok=True)
    abhl_path = os.path.join(OUT_DIR, "ABHL.tsv")

    with open(abhl_path, "w", encoding="utf-8") as fout:
        fout.write("ABHL\teStrong\tlexeme\tcontent\n")
        for k in sorted_keys:
            aid = key_to_id[k]
            ent = entries[k]
            head = ent["lex_cnt"].most_common(1)[0][0]
            translit = ent["translit_cnt"].most_common(1)[0][0] if ent["translit_cnt"] else ""
            pron = ent["pron_cnt"].most_common(1)[0][0] if ent["pron_cnt"] else ""
            lang_label = "Biblical Aramaic" if ent["aram"] else "Biblical Hebrew"
            pos_list = ", ".join(POS_NAMES.get(p, p.capitalize()) for p, _ in ent["pos_cnt"].most_common(3)) or "Lexeme"
            es_str = ent["es"]
            es_first = es_str.split(",")[0].strip() if es_str else ""

            parts = []
            # 1. Header
            tp_str = f" (<i>{html.escape(translit)}</i>" + (f" / {html.escape(pron)}" if pron else "") + ")" if translit else ""
            parts.append(
                f"<p><b><heb>{html.escape(head)}</heb></b>{tp_str} — "
                f"<b>{lang_label}</b> · {pos_list} · <b>{ent['count']:,}×</b> across {len(ent['book_cnt'])} OT book{'s' if len(ent['book_cnt']) != 1 else ''}</p>"
            )

            # 2. Core Meaning & Contextual Gloss Spectrum
            t_morph, t_gloss, t_outline = tbesh.get(es_first, ("", "", "")) if es_first else ("", "", "")
            top_glosses = ent["gloss_cnt"].most_common(8)
            g_spec = ", ".join(f"<i>{html.escape(g)}</i> ({c:,}×)" for g, c in top_glosses)
            if t_gloss:
                parts.append(
                    f"<p><b>Core Meaning:</b> <i>{html.escape(t_gloss)}</i>"
                    + (f"<br><b>Corpus Renderings:</b> {g_spec}" if g_spec else "")
                    + "</p>"
                )
            elif g_spec:
                parts.append(f"<p><b>Core Meaning &amp; Renderings:</b> {g_spec}</p>")

            # 3. Curated Theological & Syntactic Note (when available)
            if es_first in HEB_SCHOLARLY_NOTES:
                parts.append(f"<p>{HEB_SCHOLARLY_NOTES[es_first]}</p>")

            # 4. Indented Semantic Outline (properly formatted with <br> — NEVER 1 wall-of-text paragraph!)
            if t_outline:
                parts.append(f"<p><b>Semantic Outline:</b><br>{t_outline}</p>")

            # 5. Full Binyan (Stem) & Conjugation Paradigm Analysis OR Noun State/Number Paradigm
            if ent["stem_cnt"]:
                parts.append("<p><b>Stem (Binyan) &amp; Conjugation Paradigm:</b></p>")
                for stem, scnt in ent["stem_cnt"].most_common():
                    sname, sforce = STEM_INFO.get(stem, (stem.capitalize(), "verbal stem"))
                    sub_lis = []
                    for conj_label, ccnt in ent["stem_conj_cnt"][stem].most_common(8):
                        forms = ", ".join(f"<heb>{html.escape(fm)}</heb>" for fm, _ in ent["stem_conj_forms"][stem][conj_label].most_common(5))
                        cgloss = ", ".join(f"<i>{html.escape(g)}</i>" for g, _ in ent["stem_conj_gloss"][stem][conj_label].most_common(3))
                        refs = ", ".join(format_ref(*r) for r in pick_diverse_refs(ent["stem_conj_refs"][stem][conj_label], 4))
                        g_part = f" ({cgloss})" if cgloss else ""
                        sub_lis.append(f"<li><b>{conj_label}</b> ({ccnt:,}×){g_part}: {forms} — {refs}</li>")
                    parts.append(f"<p><b>{sname}</b> (<i>{sforce}</i>; <b>{scnt:,}×</b>)</p><ul>{''.join(sub_lis)}</ul>")
            elif ent["state_cnt"]:
                sub_lis = []
                for st_key, scnt in ent["state_cnt"].most_common(6):
                    forms = ", ".join(f"<heb>{html.escape(fm)}</heb>" for fm, _ in ent["state_forms"][st_key].most_common(5))
                    refs = ", ".join(format_ref(*r) for r in pick_diverse_refs(ent["state_refs"][st_key], 4))
                    sub_lis.append(f"<li><b>{st_key}</b> ({scnt:,}×): {forms} — {refs}</li>")
                parts.append(f"<p><b>Morphological &amp; Syntactic Paradigm:</b></p><ul>{''.join(sub_lis)}</ul>")
            elif ent["sample_refs"]:
                refs = ", ".join(format_ref(*r) for r in pick_diverse_refs(ent["sample_refs"], 6))
                forms = ", ".join(f"<heb>{html.escape(fm)}</heb>" for fm, _ in ent["forms_cnt"].most_common(6))
                parts.append(f"<p><b>Attested Forms:</b> {forms}<br><b>Representative Occurrences:</b> {refs}</p>")

            # 6. Corpus-Verified Syntactic Collocations
            top_collocs = [(ph, cnt) for ph, cnt in ent["colloc_cnt"].most_common(6) if cnt >= 2]
            if top_collocs:
                c_lis = []
                for (ph_heb, ph_en), cnt in top_collocs:
                    refs = ", ".join(format_ref(*r) for r in pick_diverse_refs(ent["colloc_refs"][(ph_heb, ph_en)], 3))
                    en_part = f" (<i>{html.escape(ph_en)}</i>)" if ph_en else ""
                    c_lis.append(f"<li><heb>{html.escape(ph_heb)}</heb>{en_part} — {cnt:,}× ({refs})</li>")
                parts.append(f"<p><b>Recurring Collocations &amp; Phrase Patterns:</b></p><ul>{''.join(c_lis)}</ul>")

            # 7. Canonical Distribution & Top Books
            sec_str = " · ".join(f"{sec}: {cnt:,}" for sec, cnt in ent["section_cnt"].most_common())
            top_bks = ", ".join(f"{BOOK_NAMES.get(b, b)} ({cnt:,})" for b, cnt in ent["book_cnt"].most_common(6))
            parts.append(f"<p><b>Canonical Distribution:</b> {sec_str}<br><b>Primary Books:</b> {top_bks}</p>")

            # 8. Cognate Root Family
            r = cons_root(head)
            sibs = [(sid, shead) for sid, shead, _ in sorted(root_to_ids.get(r, ()), key=lambda x: -x[2]) if sid != aid][:10]
            if sibs:
                sib_links = ", ".join(f'<entry onclick="abhlid(\'{sid}\')"><heb>{html.escape(shead)}</heb></entry>' for sid, shead in sibs)
                parts.append(f"<p><b>Cognate Root Family (<heb>{html.escape(r)}</heb>):</b> {sib_links}</p>")

            # 9. Cross-References Footer
            xrefs = []
            if es_str:
                es_links = ", ".join(f'<entry onclick="lex(\'{x.strip()}\')">{x.strip()}</entry>' for x in es_str.split(",") if x.strip())
                xrefs.append(f"<b>eStrong:</b> {es_links}")
            if ent["halot"]:
                hl = ", ".join(f'<entry onclick="halotid(\'{x}\')">{x}</entry>' for x in sorted(ent["halot"])[:6])
                xrefs.append(f"<b>HALOT:</b> {hl}")
            if ent["bdbe"]:
                bl = ", ".join(f'<entry onclick="bdbeid(\'{x}\')">{x}</entry>' for x in sorted(ent["bdbe"])[:6])
                xrefs.append(f"<b>BDBE:</b> {bl}")
            if ent["chalot"]:
                cl = ", ".join(f'<entry onclick="chalotid(\'{x}\')">{x}</entry>' for x in sorted(ent["chalot"])[:6])
                xrefs.append(f"<b>CHALOT:</b> {cl}")
            if xrefs:
                parts.append(f"<hr><p><b>Cross-References:</b> {' | '.join(xrefs)}</p>")

            content_html = "".join(parts).replace("\t", " ").replace("\n", " ")
            fout.write(f"{aid}\t{es_str}\t{head}\t{content_html}\n")

    # 6. Build mapping_ABHL.tsv
    map_path = os.path.join(OUT_DIR, "mapping_ABHL.tsv")
    with open(map_path, "w", encoding="utf-8") as fmap:
        fmap.write("WordID\tBook\tChapter\tVerse\tFormattedWord\tLexeme\tABHL\tBDBEContextSpecific\tCHALOTContextSpecific\tHALOTContextSpecific\teStrongContextSpecific\n")
        for wid in ot_order:
            b, c, v, fw, lex, bdbe, chalot, halot, es = audited[wid]
            aid = key_to_id[row_to_key[wid]]
            fmap.write(f"{wid}\t{b}\t{c}\t{v}\t{fw}\t{lex}\t{aid}\t{bdbe}\t{chalot}\t{halot}\t{es}\n")

    print(f"Built upgraded {abhl_path}: {len(sorted_keys)} entries and {map_path}: {len(ot_order)} rows in {time.time()-t0:.2f}s")


if __name__ == "__main__":
    main()
