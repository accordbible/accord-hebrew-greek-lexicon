#!/usr/bin/env python3
"""Build ABGL.tsv (AccordBible Greek Lexicon — unified NT + LXX),
mapping_ABGL.tsv (all NT rows), and mapping_ABGL_LXX.tsv (all LXX rows)
in lexicons/ABHL_ABGL/ using audited full_audits/morphology.tsv & morphologyLXX.tsv
plus morphology.sqlite & morphologyLXX.sqlite (read-only).

Scholarly-grade, 100% original, corpus-grounded entries in clean multi-section BibleMate native HTML:
- Properly indented multi-line Semantic Outline (CC-BY TBESG sense tree, never smashed into 1 paragraph)
- Dedicated Septuagint (LXX) section with full Tense/Voice or Case/Number paradigm, attested forms,
  genre-diverse clickable verse citations, primary books, and recurring LXX collocations
- Dedicated New Testament (NT) section with full Tense/Voice or Case/Number paradigm, attested forms,
  genre-diverse clickable verse citations, primary books, and recurring NT collocations
- Explicit LXX -> NT Contextual & Semantic Bridge when attested in both corpora
- Curated theological notes, related Greek word family links, and interactive cross-references.
"""
import html
import os
import re
import sqlite3
import sys
import time
import unicodedata
from collections import Counter, defaultdict

sys.path.insert(0, "/home/eliran/.gemini/antigravity/brain/c1e5e9b6-321f-45ab-809c-711ae425b8b6/scratch")
from scholarly_notes_grk import GRK_SCHOLARLY_NOTES

AUD_MORPH = "/home/eliran/dev/biblematedata-data-custom/lexicons/full_audits/morphology.tsv"
AUD_LXX = "/home/eliran/dev/biblematedata-data-custom/lexicons/full_audits/morphologyLXX.tsv"
MORPH_DB = "/home/eliran/biblemate/data/morphology.sqlite"
LXX_DB = "/home/eliran/biblemate/data/morphologyLXX.sqlite"
TBESG_FILE = "/home/eliran/dev/biblematedata-data-custom/lexicons/lexicon_mapping_working/000-TBESG - Translators Brief lexicon of Extended Strongs for Greek - STEPBible.org CC BY.txt"
OUT_DIR = "/home/eliran/dev/biblematedata-data-custom/lexicons/ABHL_ABGL"

BOOK_NAMES = {
    1: "Gen", 2: "Exod", 3: "Lev", 4: "Num", 5: "Deut", 6: "Josh", 7: "Judg", 8: "Ruth",
    9: "1Sam", 10: "2Sam", 11: "1Kgs", 12: "2Kgs", 13: "1Chr", 14: "2Chr", 15: "Ezra", 16: "Neh",
    17: "Esth", 18: "Job", 19: "Ps", 20: "Prov", 21: "Eccl", 22: "Song", 23: "Isa", 24: "Jer",
    25: "Lam", 26: "Ezek", 27: "Dan", 28: "Hos", 29: "Joel", 30: "Amos", 31: "Obad", 32: "Jonah",
    33: "Mic", 34: "Nah", 35: "Hab", 36: "Zeph", 37: "Hag", 38: "Zech", 39: "Mal",
    40: "Matt", 41: "Mark", 42: "Luke", 43: "John", 44: "Acts", 45: "Rom", 46: "1Cor", 47: "2Cor",
    48: "Gal", 49: "Eph", 50: "Phil", 51: "Col", 52: "1Thess", 53: "2Thess", 54: "1Tim", 55: "2Tim",
    56: "Titus", 57: "Phlm", 58: "Heb", 59: "Jas", 60: "1Pet", 61: "2Pet", 62: "1John", 63: "2John",
    64: "3John", 65: "Jude", 66: "Rev",
    70: "Bar", 73: "Bel", 75: "Sus", 77: "1Esdr", 79: "EpJer", 80: "Jdt", 81: "1Mac", 82: "2Mac",
    83: "3Mac", 84: "4Mac", 87: "Sir", 88: "Tob", 89: "Wis", 90: "PsSol", 91: "Od",
}

_LEADING_ZERO_RE = re.compile(r"^G0+(\d+)")
_TAG_RE = re.compile(r"<[^>]+>")

VALID_SUPPLETIVE_ES = {
    "G1473", "G3450", "G3427", "G3165", "G1700", "G1698", "G1691", "G2249", "G2257", "G2254", "G2248",
    "G4771", "G4675", "G4671", "G4571", "G5210", "G5216", "G5213", "G5209",
    "G3004", "G2036", "G2068", "G5315", "G3708", "G2064", "G5342", "G622", "G4672",
}

_STOP_GRK = {
    "ὁ", "καί", "δέ", "ἐν", "εἰς", "ἐκ", "ἐπί", "πρός", "ἀπό", "διά", "μετά", "κατά", "περί", "ὑπό",
    "αὐτός", "οὗτος", "ὅς", "ὅτι", "οὐ", "μή", "γάρ", "ἀλλά", "εἰ", "ὡς", "ἵνα", "οὖν", "τέ", "ἤ",
}

TENSE_MAP = {"P": "Present", "I": "Imperfect", "F": "Future", "A": "Aorist", "X": "Perfect", "Y": "Pluperfect"}
VOICE_MAP = {"A": "Active", "M": "Middle", "P": "Passive", "E": "Mid/Pass", "D": "Mid Deponent", "O": "Pass Deponent", "N": "Mid/Pass Dep"}
MOOD_MAP = {"I": "Indicative", "S": "Subjunctive", "O": "Optative", "M": "Imperative", "D": "Imperative", "N": "Infinitive", "P": "Participle"}
CASE_MAP = {"N": "Nominative", "G": "Genitive", "D": "Dative", "A": "Accusative", "V": "Vocative"}
NUM_MAP = {"S": "Singular", "P": "Plural"}


def nfkc(s: str) -> str:
    return unicodedata.normalize("NFKC", (s or "").strip())


def strip_grk(s: str) -> str:
    nfd = unicodedata.normalize("NFD", nfkc(s))
    return re.sub(r"[^α-ω]", "", "".join(c for c in nfd if unicodedata.category(c) != "Mn").lower())


def clean_gloss(g: str) -> str:
    g = (g or "").strip()
    g = re.sub(r"\[[^\]]*\]\+?", "", g).strip(" ,;:+/-.\"'”’“‘")
    g = re.sub(r"\s+", " ", g)
    return g


def nt_section(b: int) -> str:
    if 40 <= b <= 43:
        return "Gospels"
    if b == 44:
        return "Acts"
    if 45 <= b <= 57:
        return "Pauline Epistles"
    if 58 <= b <= 65:
        return "General Epistles"
    return "Revelation"


def lxx_section(b: int) -> str:
    if 1 <= b <= 5:
        return "Pentateuch"
    if 6 <= b <= 17:
        return "Historical Books"
    if 18 <= b <= 22:
        return "Poetry & Wisdom"
    if 23 <= b <= 39:
        return "Prophets"
    return "Deuterocanonical"


def format_ref(b: int, c: int, v: int) -> str:
    bn = BOOK_NAMES.get(b, f"Bk{b}")
    return f'<ref onclick="bcv({b},{c},{v})">{bn} {c}:{v}</ref>'


def pick_diverse_refs(refs_list: list[tuple[int, int, int]], limit: int = 5) -> list[tuple[int, int, int]]:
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


def pos_from_nt_mc(mc: str) -> str:
    p = (mc or "").split("-")[0]
    return {
        "N": "Noun", "V": "Verb", "A": "Adjective", "ADV": "Adverb", "PREP": "Preposition",
        "CONJ": "Conjunction", "T": "Definite Article", "P": "Personal Pronoun",
        "D": "Demonstrative Pronoun", "R": "Relative Pronoun", "I": "Interrogative Pronoun",
        "X": "Indefinite Pronoun", "F": "Reflexive Pronoun", "C": "Reciprocal Pronoun",
        "PRT": "Particle", "INJ": "Interjection", "COND": "Conditional", "HEB": "Hebrew Transliteration",
    }.get(p, "Greek Lexeme")


def pos_from_lxx_mc(mc: str) -> str:
    p = (mc or "").split(".")[0]
    return {
        "N": "Noun", "V": "Verb", "A": "Adjective", "D": "Adverb", "P": "Preposition",
        "C": "Conjunction", "RA": "Definite Article", "RP": "Personal Pronoun",
        "RD": "Demonstrative Pronoun", "RR": "Relative Pronoun", "RI": "Interrogative Pronoun",
        "RX": "Indefinite Pronoun", "I": "Interjection", "X": "Particle", "M": "Numeral",
    }.get(p, "Greek Lexeme")


def paradigm_bucket_nt(mc: str) -> str:
    parts = (mc or "").split("-")
    if not parts:
        return ""
    pos = parts[0]
    if pos == "V" and len(parts) >= 2:
        code = parts[1].lstrip("2")
        if len(code) >= 3:
            t = TENSE_MAP.get(code[0], "")
            v = VOICE_MAP.get(code[1], "")
            m = MOOD_MAP.get(code[2], "")
            if t and v:
                return f"{t} {v}" + (f" {m}" if m in ("Participle", "Infinitive", "Imperative") else "")
    elif pos in ("N", "A", "T", "P", "D", "R", "I", "X", "F") and len(parts) >= 2:
        code = parts[1]
        if len(code) >= 2 and code[0] in CASE_MAP and code[1] in NUM_MAP:
            return f"{CASE_MAP[code[0]]} {NUM_MAP[code[1]]}"
    return ""


def paradigm_bucket_lxx(mc: str) -> str:
    parts = (mc or "").split(".")
    if len(parts) < 2:
        return ""
    pos, code = parts[0], parts[1]
    if pos == "V" and len(code) >= 3:
        t = TENSE_MAP.get(code[0], "")
        v = VOICE_MAP.get(code[1], "")
        m = MOOD_MAP.get(code[2], "")
        if t and v:
            return f"{t} {v}" + (f" {m}" if m in ("Participle", "Infinitive", "Imperative") else "")
    elif pos in ("N", "A", "RA", "RP", "RD", "RR", "RI", "RX") and len(code) >= 2:
        if code[0] in CASE_MAP and code[1] in NUM_MAP:
            return f"{CASE_MAP[code[0]]} {NUM_MAP[code[1]]}"
    return ""


def format_tbesg_outline(raw_meaning: str) -> str:
    """Extract clean, indented multi-line sense summary from CC-BY TBESG (never a wall of text)."""
    if not raw_meaning:
        return ""
    lines = re.split(r"<br\s*/?>", raw_meaning, flags=re.IGNORECASE)
    out = []
    for ln in lines:
        txt = _TAG_RE.sub("", ln).strip()
        if not txt or txt == "(AS)" or txt.startswith("[in LXX:"):
            continue
        # Match Abbott-Smith sense markers like __1., __(a), __2.
        m = re.match(r"^(__+)(\d+\.|\([a-z]\)|[I|V|X]+\.)\s*(.*)$", txt)
        if m:
            dashes, marker, body = m.group(1), m.group(2), m.group(3)
            depth = 1 if marker.startswith("(") else 0
            indent = "&nbsp;&nbsp;&nbsp;&nbsp;" * depth
            # Trim overly long citation lists to keep it crisp and modern
            if len(body) > 220:
                body = body[:217].rsplit(" ", 1)[0] + "..."
            out.append(f"{indent}<b>{html.escape(marker)}</b> {html.escape(body)}")
        elif len(out) == 0 and len(txt) < 180 and not txt.startswith("†"):
            # Skip raw headword repeat line
            continue
    return "<br>".join(out[:12])


def load_tbesg() -> dict[str, tuple[str, str, str, str]]:
    out = {}
    with open(TBESG_FILE, encoding="utf-8") as f:
        for line in f:
            if not line.startswith("G"):
                continue
            p = line.rstrip("\n").split("\t")
            if len(p) >= 7:
                es = _LEADING_ZERO_RE.sub(r"G\1", p[0].strip())
                if es not in out:
                    meaning = p[7] if len(p) > 7 else ""
                    out[es] = (nfkc(p[3]), p[5].strip(), p[6].strip(), format_tbesg_outline(meaning))
    return out


def make_empty_entry(es: str):
    return {
        "es": es,
        "lex_cnt": Counter(),
        "nt_lex_cnt": Counter(),
        "lxx_lex_cnt": Counter(),
        "translit_cnt": Counter(),
        "pron_cnt": Counter(),
        "pos_cnt": Counter(),
        "nt_count": 0,
        "lxx_count": 0,
        "nt_books": Counter(),
        "lxx_books": Counter(),
        "nt_sec": Counter(),
        "lxx_sec": Counter(),
        "nt_forms": Counter(),
        "lxx_forms": Counter(),
        "nt_gloss": Counter(),
        "lxx_gloss": Counter(),
        "nt_paradigm": Counter(),
        "nt_p_forms": defaultdict(Counter),
        "nt_p_refs": defaultdict(list),
        "lxx_paradigm": Counter(),
        "lxx_p_forms": defaultdict(Counter),
        "lxx_p_refs": defaultdict(list),
        "nt_refs": [],
        "lxx_refs": [],
        "nt_colloc": Counter(),
        "nt_colloc_refs": defaultdict(list),
        "lxx_colloc": Counter(),
        "lxx_colloc_refs": defaultdict(list),
        "bdag": set(),
        "lsj": set(),
    }


def lex_compatible(lex: str, primary_lex: str, es: str) -> bool:
    if es in VALID_SUPPLETIVE_ES:
        return True
    a, b = strip_grk(lex.split(",")[0]), strip_grk(primary_lex.split(",")[0])
    if not a or not b:
        return True
    return a[0] == b[0]


def main():
    t0 = time.time()
    tbesg = load_tbesg()

    # 1. Load audited NT rows
    nt_audited = {}
    nt_order = []
    with open(AUD_MORPH, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            b = int(p[1])
            if b < 40:
                continue
            wid = int(p[0])
            nt_audited[wid] = (b, int(p[2]), int(p[3]), p[4], p[5], p[9], p[10], p[11])
            nt_order.append(wid)

    # 2. Load NT metadata
    conn = sqlite3.connect(f"file:{MORPH_DB}?mode=ro", uri=True)
    nt_meta = {}
    for row in conn.execute(
        "SELECT WordID, MorphologyCode, Transliteration, Pronunciation, Interlinear, Gloss "
        "FROM morphology WHERE Book >= 40"
    ):
        nt_meta[row[0]] = row[1:]
    conn.close()

    # 3. Load audited LXX rows
    lxx_audited = {}
    lxx_order = []
    with open(AUD_LXX, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            wid = int(p[0])
            lxx_audited[wid] = (int(p[1]), int(p[2]), int(p[3]), p[4], p[5], p[9], p[10], p[11])
            lxx_order.append(wid)

    # 4. Load LXX metadata
    lconn = sqlite3.connect(f"file:{LXX_DB}?mode=ro", uri=True)
    lxx_meta = {}
    for row in lconn.execute(
        "SELECT WordID, MorphologyCode, Transliteration, Pronunciation, Interlinear FROM morphology"
    ):
        lxx_meta[row[0]] = row[1:]
    lconn.close()

    # 5. Build unified ABGL entries + verse-level collocations
    entries = {}
    es_primary_lex = {}
    nt_row_key = {}
    lxx_row_key = {}
    nt_verse_toks = defaultdict(list)
    lxx_verse_toks = defaultdict(list)

    for wid in nt_order:
        b, c, v, fw, lex, bdag, lsj, es = nt_audited[wid]
        mc, translit, pron, inter, gloss = nt_meta.get(wid, ("", "", "", "", ""))
        nlex = nfkc(lex)
        key = es if es else f"LEX:{nlex}"
        if es and es not in es_primary_lex:
            es_primary_lex[es] = nlex
        nt_row_key[wid] = key

        ent = entries.get(key)
        if ent is None:
            ent = make_empty_entry(es)
            entries[key] = ent

        ent["nt_count"] += 1
        ent["lex_cnt"][nlex] += 1
        ent["nt_lex_cnt"][nlex] += 1
        if translit:
            ent["translit_cnt"][translit] += 1
        if pron:
            ent["pron_cnt"][pron] += 1
        pos = pos_from_nt_mc(mc)
        ent["pos_cnt"][pos] += 1
        ent["nt_books"][b] += 1
        ent["nt_sec"][nt_section(b)] += 1
        if fw:
            ent["nt_forms"][nfkc(fw)] += 1
        cg = clean_gloss(gloss) or clean_gloss(inter)
        if cg:
            ent["nt_gloss"][cg.lower()] += 1
        bcv = (b, c, v)
        if len(ent["nt_refs"]) < 25:
            ent["nt_refs"].append(bcv)
        pb = paradigm_bucket_nt(mc)
        if pb:
            ent["nt_paradigm"][pb] += 1
            if fw:
                ent["nt_p_forms"][pb][nfkc(fw)] += 1
            if len(ent["nt_p_refs"][pb]) < 15:
                ent["nt_p_refs"][pb].append(bcv)
        for x in (bdag or "").split(","):
            if x.strip():
                ent["bdag"].add(x.strip())
        for x in (lsj or "").split(","):
            if x.strip():
                ent["lsj"].add(x.strip())
        if nlex not in _STOP_GRK and pos in ("Noun", "Verb", "Adjective"):
            nt_verse_toks[bcv].append((key, nlex, cg))

    for wid in lxx_order:
        b, c, v, fw, lex, bdag, lsj, es = lxx_audited[wid]
        mc, translit, pron, inter = lxx_meta.get(wid, ("", "", "", ""))
        nlex = nfkc(lex)
        if es:
            anchor = es_primary_lex.get(es) or (tbesg[es][0] if es in tbesg else nlex)
            key = es if lex_compatible(nlex, anchor, es) else f"LEX:{nlex}"
        else:
            key = f"LEX:{nlex}"
        lxx_row_key[wid] = key

        ent = entries.get(key)
        if ent is None:
            ent = make_empty_entry(es if key == es else "")
            entries[key] = ent

        ent["lxx_count"] += 1
        ent["lex_cnt"][nlex] += 1
        ent["lxx_lex_cnt"][nlex] += 1
        if translit:
            ent["translit_cnt"][translit] += 1
        if pron:
            ent["pron_cnt"][pron] += 1
        pos = pos_from_lxx_mc(mc)
        ent["pos_cnt"][pos] += 1
        ent["lxx_books"][b] += 1
        ent["lxx_sec"][lxx_section(b)] += 1
        if fw:
            ent["lxx_forms"][nfkc(fw)] += 1
        cg = clean_gloss(inter)
        if cg:
            ent["lxx_gloss"][cg.lower()] += 1
        bcv = (b, c, v)
        if len(ent["lxx_refs"]) < 25:
            ent["lxx_refs"].append(bcv)
        pb = paradigm_bucket_lxx(mc)
        if pb:
            ent["lxx_paradigm"][pb] += 1
            if fw:
                ent["lxx_p_forms"][pb][nfkc(fw)] += 1
            if len(ent["lxx_p_refs"][pb]) < 15:
                ent["lxx_p_refs"][pb].append(bcv)
        for x in (bdag or "").split(","):
            if x.strip():
                ent["bdag"].add(x.strip())
        for x in (lsj or "").split(","):
            if x.strip():
                ent["lsj"].add(x.strip())
        if nlex not in _STOP_GRK and pos in ("Noun", "Verb", "Adjective"):
            lxx_verse_toks[bcv].append((key, nlex, cg))

    # Extract recurring NT and LXX collocations
    for bcv, toks in nt_verse_toks.items():
        for i in range(len(toks) - 1):
            k1, l1, g1 = toks[i]
            k2, l2, g2 = toks[i + 1]
            if k1 == k2:
                continue
            ph = (f"{l1} + {l2}", f"{g1} + {g2}" if (g1 and g2) else "")
            entries[k1]["nt_colloc"][ph] += 1
            if len(entries[k1]["nt_colloc_refs"][ph]) < 5:
                entries[k1]["nt_colloc_refs"][ph].append(bcv)

    for bcv, toks in lxx_verse_toks.items():
        for i in range(len(toks) - 1):
            k1, l1, g1 = toks[i]
            k2, l2, g2 = toks[i + 1]
            if k1 == k2:
                continue
            ph = (f"{l1} + {l2}", f"{g1} + {g2}" if (g1 and g2) else "")
            entries[k1]["lxx_colloc"][ph] += 1
            if len(entries[k1]["lxx_colloc_refs"][ph]) < 5:
                entries[k1]["lxx_colloc_refs"][ph].append(bcv)

    def pick_headword(ent):
        if ent["nt_lex_cnt"]:
            return ent["nt_lex_cnt"].most_common(1)[0][0]
        return ent["lxx_lex_cnt"].most_common(1)[0][0]

    sorted_keys = sorted(
        entries.keys(),
        key=lambda k: (strip_grk(pick_headword(entries[k])), pick_headword(entries[k]), k),
    )

    key_to_id = {}
    stem_to_ids = defaultdict(list)
    for idx, k in enumerate(sorted_keys, start=1):
        gid = f"ABGL{idx}"
        key_to_id[k] = gid
        head = pick_headword(entries[k])
        st = strip_grk(head.split(",")[0])
        if len(st) >= 5:
            stem_to_ids[st[:5]].append((gid, head, entries[k]["nt_count"] + entries[k]["lxx_count"]))

    # 7. Write upgraded ABGL.tsv
    os.makedirs(OUT_DIR, exist_ok=True)
    abgl_path = os.path.join(OUT_DIR, "ABGL.tsv")

    with open(abgl_path, "w", encoding="utf-8") as fout:
        fout.write("ABGL\teStrong\tlexeme\tcontent\n")
        for k in sorted_keys:
            gid = key_to_id[k]
            ent = entries[k]
            head = pick_headword(ent)
            translit = ent["translit_cnt"].most_common(1)[0][0] if ent["translit_cnt"] else ""
            pron = ent["pron_cnt"].most_common(1)[0][0] if ent["pron_cnt"] else ""
            pos_list = ", ".join(p for p, _ in ent["pos_cnt"].most_common(2)) or "Greek Lexeme"
            es_str = ent["es"]
            nt_c, lxx_c = ent["nt_count"], ent["lxx_count"]

            if nt_c > 0 and lxx_c > 0:
                badge = f"<b>NT &amp; LXX</b> (NT: {nt_c:,}× in {len(ent['nt_books'])} books · LXX: {lxx_c:,}× in {len(ent['lxx_books'])} books)"
            elif nt_c > 0:
                badge = f"<b>NT only</b> ({nt_c:,}× in {len(ent['nt_books'])} NT book{'s' if len(ent['nt_books']) != 1 else ''})"
            else:
                badge = f"<b>LXX only</b> ({lxx_c:,}× in {len(ent['lxx_books'])} LXX book{'s' if len(ent['lxx_books']) != 1 else ''})"

            parts = []
            tp_str = f" (<i>{html.escape(translit)}</i>" + (f" / {html.escape(pron)}" if pron else "") + ")" if translit else ""
            parts.append(f"<p><b><grk>{html.escape(head)}</grk></b>{tp_str} — {pos_list} · {badge}</p>")

            # Core Meaning & Gloss Spectrum
            t_gloss = tbesg.get(es_str, ("", "", "", ""))[2] if es_str else ""
            t_outline = tbesg.get(es_str, ("", "", "", ""))[3] if es_str else ""
            combined_g = (ent["nt_gloss"] + ent["lxx_gloss"]).most_common(8)
            g_spec = ", ".join(f"<i>{html.escape(g)}</i> ({c:,}×)" for g, c in combined_g)
            if t_gloss:
                parts.append(
                    f"<p><b>Core Meaning:</b> <i>{html.escape(t_gloss)}</i>"
                    + (f"<br><b>Corpus Renderings:</b> {g_spec}" if g_spec else "")
                    + "</p>"
                )
            elif g_spec:
                parts.append(f"<p><b>Core Meaning &amp; Renderings:</b> {g_spec}</p>")

            # Curated theological/scholarly note
            if es_str in GRK_SCHOLARLY_NOTES:
                parts.append(f"<p>{GRK_SCHOLARLY_NOTES[es_str]}</p>")

            # Indented Semantic Outline
            if t_outline:
                parts.append(f"<p><b>Semantic Outline:</b><br>{t_outline}</p>")

            # Dedicated LXX Section
            if lxx_c > 0:
                sec_s = " · ".join(f"{s}: {c:,}" for s, c in ent["lxx_sec"].most_common())
                bks_s = ", ".join(f"{BOOK_NAMES.get(b, b)} ({c:,})" for b, c in ent["lxx_books"].most_common(6))
                parts.append(f"<p><b>Septuagint (LXX) Context ({lxx_c:,}×):</b><br><b>Distribution:</b> {sec_s}<br><b>Primary Books:</b> {bks_s}</p>")
                if ent["lxx_paradigm"]:
                    lis = []
                    for pb, cnt in ent["lxx_paradigm"].most_common(6):
                        fms = ", ".join(f"<grk>{html.escape(fm)}</grk>" for fm, _ in ent["lxx_p_forms"][pb].most_common(4))
                        rfs = ", ".join(format_ref(*r) for r in pick_diverse_refs(ent["lxx_p_refs"][pb], 3))
                        lis.append(f"<li><b>{pb}</b> ({cnt:,}×): {fms} — {rfs}</li>")
                    parts.append(f"<ul>{''.join(lis)}</ul>")
                else:
                    fms = ", ".join(f"<grk>{html.escape(fm)}</grk>" for fm, _ in ent["lxx_forms"].most_common(5))
                    rfs = ", ".join(format_ref(*r) for r in pick_diverse_refs(ent["lxx_refs"], 5))
                    parts.append(f"<p><b>LXX Forms:</b> {fms} — {rfs}</p>")
                top_lc = [(ph, c) for ph, c in ent["lxx_colloc"].most_common(4) if c >= 2]
                if top_lc:
                    clis = []
                    for (pg, pe), cnt in top_lc:
                        rfs = ", ".join(format_ref(*r) for r in pick_diverse_refs(ent["lxx_colloc_refs"][(pg, pe)], 3))
                        ep = f" (<i>{html.escape(pe)}</i>)" if pe else ""
                        clis.append(f"<li><grk>{html.escape(pg)}</grk>{ep} — {cnt:,}× ({rfs})</li>")
                    parts.append(f"<p><b>LXX Collocations:</b></p><ul>{''.join(clis)}</ul>")

            # Dedicated NT Section
            if nt_c > 0:
                sec_s = " · ".join(f"{s}: {c:,}" for s, c in ent["nt_sec"].most_common())
                bks_s = ", ".join(f"{BOOK_NAMES.get(b, b)} ({c:,})" for b, c in ent["nt_books"].most_common(6))
                parts.append(f"<p><b>New Testament (NT) Context ({nt_c:,}×):</b><br><b>Distribution:</b> {sec_s}<br><b>Primary Books:</b> {bks_s}</p>")
                if ent["nt_paradigm"]:
                    lis = []
                    for pb, cnt in ent["nt_paradigm"].most_common(6):
                        fms = ", ".join(f"<grk>{html.escape(fm)}</grk>" for fm, _ in ent["nt_p_forms"][pb].most_common(4))
                        rfs = ", ".join(format_ref(*r) for r in pick_diverse_refs(ent["nt_p_refs"][pb], 3))
                        lis.append(f"<li><b>{pb}</b> ({cnt:,}×): {fms} — {rfs}</li>")
                    parts.append(f"<ul>{''.join(lis)}</ul>")
                else:
                    fms = ", ".join(f"<grk>{html.escape(fm)}</grk>" for fm, _ in ent["nt_forms"].most_common(5))
                    rfs = ", ".join(format_ref(*r) for r in pick_diverse_refs(ent["nt_refs"], 5))
                    parts.append(f"<p><b>NT Forms:</b> {fms} — {rfs}</p>")
                top_nc = [(ph, c) for ph, c in ent["nt_colloc"].most_common(4) if c >= 2]
                if top_nc:
                    clis = []
                    for (pg, pe), cnt in top_nc:
                        rfs = ", ".join(format_ref(*r) for r in pick_diverse_refs(ent["nt_colloc_refs"][(pg, pe)], 3))
                        ep = f" (<i>{html.escape(pe)}</i>)" if pe else ""
                        clis.append(f"<li><grk>{html.escape(pg)}</grk>{ep} — {cnt:,}× ({rfs})</li>")
                    parts.append(f"<p><b>NT Collocations:</b></p><ul>{''.join(clis)}</ul>")

            # LXX -> NT Bridge
            if nt_c > 0 and lxx_c > 0:
                tl = ent["lxx_gloss"].most_common(1)[0][0] if ent["lxx_gloss"] else ""
                tn = ent["nt_gloss"].most_common(1)[0][0] if ent["nt_gloss"] else ""
                if tl and tn and tl != tn:
                    bridge = (
                        f"<b>LXX → NT Bridge:</b> Spanning both corpora (LXX {lxx_c:,}× → NT {nt_c:,}×); "
                        f"primary LXX rendering <i>{html.escape(tl)}</i> vs. primary NT rendering <i>{html.escape(tn)}</i>."
                    )
                else:
                    bridge = f"<b>LXX → NT Bridge:</b> Continuous biblical Greek usage from the Septuagint ({lxx_c:,}×) into the New Testament ({nt_c:,}×)."
                parts.append(f"<p>{bridge}</p>")

            # Cognate Word Family
            st = strip_grk(head.split(",")[0])
            if len(st) >= 5:
                sibs = [(sid, shead) for sid, shead, _ in sorted(stem_to_ids.get(st[:5], ()), key=lambda x: -x[2]) if sid != gid][:8]
                if sibs:
                    sib_links = ", ".join(f'<entry onclick="abglid(\'{sid}\')"><grk>{html.escape(shead)}</grk></entry>' for sid, shead in sibs)
                    parts.append(f"<p><b>Related Greek Word Family:</b> {sib_links}</p>")

            # Cross-References Footer
            xrefs = []
            if es_str:
                xrefs.append(f'<b>eStrong:</b> <entry onclick="lex(\'{es_str}\')">{es_str}</entry>')
            if ent["bdag"]:
                bl = ", ".join(f'<entry onclick="bdagid(\'{x}\')">{x}</entry>' for x in sorted(ent["bdag"])[:6])
                xrefs.append(f"<b>BDAG:</b> {bl}")
            if ent["lsj"]:
                ll = ", ".join(f'<entry onclick="lsjid(\'{x}\')">{x}</entry>' for x in sorted(ent["lsj"])[:6])
                xrefs.append(f"<b>LSJ:</b> {ll}")
            if xrefs:
                parts.append(f"<hr><p><b>Cross-References:</b> {' | '.join(xrefs)}</p>")

            content_html = "".join(parts).replace("\t", " ").replace("\n", " ")
            fout.write(f"{gid}\t{es_str}\t{head}\t{content_html}\n")

    # 8. Write mapping_ABGL.tsv & mapping_ABGL_LXX.tsv
    map_nt_path = os.path.join(OUT_DIR, "mapping_ABGL.tsv")
    with open(map_nt_path, "w", encoding="utf-8") as fnt:
        fnt.write("WordID\tBook\tChapter\tVerse\tFormattedWord\tLexeme\tABGL\tBDAGContextSpecific\tLSJContextSpecific\teStrongContextSpecific\n")
        for wid in nt_order:
            b, c, v, fw, lex, bdag, lsj, es = nt_audited[wid]
            gid = key_to_id[nt_row_key[wid]]
            fnt.write(f"{wid}\t{b}\t{c}\t{v}\t{fw}\t{lex}\t{gid}\t{bdag}\t{lsj}\t{es}\n")

    map_lxx_path = os.path.join(OUT_DIR, "mapping_ABGL_LXX.tsv")
    with open(map_lxx_path, "w", encoding="utf-8") as flxx:
        flxx.write("WordID\tBook\tChapter\tVerse\tFormattedWord\tLexeme\tABGL\tBDAGContextSpecific\tLSJContextSpecific\teStrongContextSpecific\n")
        for wid in lxx_order:
            b, c, v, fw, lex, bdag, lsj, es = lxx_audited[wid]
            gid = key_to_id[lxx_row_key[wid]]
            flxx.write(f"{wid}\t{b}\t{c}\t{v}\t{fw}\t{lex}\t{gid}\t{bdag}\t{lsj}\t{es}\n")

    both_cnt = sum(1 for e in entries.values() if e["nt_count"] > 0 and e["lxx_count"] > 0)
    nt_only = sum(1 for e in entries.values() if e["nt_count"] > 0 and e["lxx_count"] == 0)
    lxx_only = sum(1 for e in entries.values() if e["nt_count"] == 0 and e["lxx_count"] > 0)
    print(
        f"Built upgraded {abgl_path}: {len(sorted_keys)} entries (NT&LXX={both_cnt}, NT-only={nt_only}, LXX-only={lxx_only}), "
        f"{map_nt_path}: {len(nt_order)} rows, {map_lxx_path}: {len(lxx_order)} rows in {time.time()-t0:.2f}s"
    )


if __name__ == "__main__":
    main()
