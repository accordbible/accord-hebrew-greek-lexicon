#!/usr/bin/env python3
"""Enrich ABHL and ABGL to v1.1 by integrating /home/eliran/dev/bible-names (v6).

Integrates curated onomastic data (preserving existing morphology.sqlite /
morphologyLXX.sqlite Transliteration & Pronunciation headers):
  1. Direct OT & NT WordID joins from word_name_map_master_v6.tsv
  2. Curated English/Chinese names, categories, etymological meanings + confidence,
     first occurrences (clickable bcv links), and renaming/alias cross-links
     (v3_additional_features/name_aliases.tsv, name_first_occurrence.tsv)
  3. Concise contextual name-variant summaries (name_overrides_by_verse.tsv)
  4. BibleMate People (exlbpID) & Location (exlblID) IDs in Cross-References
  5. LXX-to-OT verse-aligned proper-name bridging for LXX-only ABGL entries
     (adding Hebrew source lemma link, ABT_EN/ABT_TC, curated meaning, and exlb IDs)

Idempotent: safe to re-run anytime. Recompiles ABHL.lexicon and ABGL.lexicon
into both lexicons/lexicons/ and /home/eliran/biblemate/data/lexicons/.
"""

import html
import os
import re
import sqlite3
import subprocess
import sys
import time
from collections import Counter, defaultdict

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AB_DIR = os.path.join(REPO_ROOT, "lexicons", "ABHL_ABGL")
NAMES_DIR = "/home/eliran/dev/bible-names"
V6_MAP = os.path.join(NAMES_DIR, "word_name_map_master_v6.tsv")
ALIASES_FILE = os.path.join(NAMES_DIR, "v3_additional_features", "name_aliases.tsv")
FIRST_OCC_FILE = os.path.join(NAMES_DIR, "v3_additional_features", "name_first_occurrence.tsv")
OVERRIDES_FILE = os.path.join(NAMES_DIR, "rebuild_v2_with_v3_fixes_applied", "name_overrides_by_verse.tsv")
LXX_DB = "/home/eliran/biblemate/data/morphologyLXX.sqlite"
COMPILER_SCRIPT = os.path.join(REPO_ROOT, "scripts", "compile_abhl_abgl_lexicons.py")

BOOK_ABBR = {
    1: "Gen", 2: "Exod", 3: "Lev", 4: "Num", 5: "Deut", 6: "Josh", 7: "Judg", 8: "Ruth",
    9: "1Sam", 10: "2Sam", 11: "1Kgs", 12: "2Kgs", 13: "1Chr", 14: "2Chr", 15: "Ezra", 16: "Neh",
    17: "Esth", 18: "Job", 19: "Ps", 20: "Prov", 21: "Eccl", 22: "Song", 23: "Isa", 24: "Jer",
    25: "Lam", 26: "Ezek", 27: "Dan", 28: "Hos", 29: "Joel", 30: "Amos", 31: "Obad", 32: "Jonah",
    33: "Mic", 34: "Nah", 35: "Hab", 36: "Zeph", 37: "Hag", 38: "Zech", 39: "Mal",
    40: "Matt", 41: "Mark", 42: "Luke", 43: "John", 44: "Acts", 45: "Rom", 46: "1Cor", 47: "2Cor",
    48: "Gal", 49: "Eph", 50: "Phil", 51: "Col", 52: "1Thess", 53: "2Thess", 54: "1Tim", 55: "2Tim",
    56: "Titus", 57: "Phlm", 58: "Heb", 59: "Jas", 60: "1Pet", 61: "2Pet", 62: "1John", 63: "2John",
    64: "3John", 65: "Jude", 66: "Rev",
}


def bcv_link(b: int, c: int, v: int, label: str = "") -> str:
    txt = label or f"{BOOK_ABBR.get(b, f'Bk{b}')} {c}:{v}"
    return f'<ref onclick="bcv({b},{c},{v})">{html.escape(txt)}</ref>'


def norm_en(s: str) -> str:
    return re.sub(r"[^a-z]", "", (s or "").lower())


def load_word_id_to_ab(map_path: str) -> dict[int, str]:
    out = {}
    with open(map_path, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 7:
                out[int(p[0])] = p[6].strip()
    return out


def load_first_occ() -> dict[str, tuple[int, int, int, str]]:
    """Map LexicalEntry token (e.g. E70113, G124) -> (book, chap, verse, first_ref)."""
    out = {}
    with open(FIRST_OCC_FILE, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 9 and p[4].isdigit():
                for tok in p[0].split(";"):
                    tok = tok.strip()
                    if tok:
                        out[tok] = (int(p[4]), int(p[6]), int(p[7]), p[8].strip())
    return out


def load_aliases() -> dict[str, tuple[str, str]]:
    """Map alias_group -> note."""
    notes = {}
    with open(ALIASES_FILE, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 3:
                notes[p[1].strip()] = p[2].strip()
    return notes


def load_overrides(ot_wid_to_abhl: dict[int, str], nt_wid_to_abgl: dict[int, str]):
    """Aggregate name_overrides_by_verse.tsv per ABHL#/ABGL#."""
    ov = defaultdict(lambda: defaultdict(list))
    with open(OVERRIDES_FILE, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 8:
                continue
            b, c, v, wid = int(p[1]), int(p[2]), int(p[3]), int(p[4])
            en, tc = p[6].strip(), p[7].strip()
            aid = ot_wid_to_abhl.get(wid) if b <= 39 else nt_wid_to_abgl.get(wid)
            if aid and en:
                ov[aid][(en, tc)].append((b, c, v))
    return ov


def build_onomastic_profiles():
    ot_wid_to_abhl = load_word_id_to_ab(os.path.join(AB_DIR, "mapping_ABHL.tsv"))
    nt_wid_to_abgl = load_word_id_to_ab(os.path.join(AB_DIR, "mapping_ABGL.tsv"))
    lxx_wid_to_abgl = load_word_id_to_ab(os.path.join(AB_DIR, "mapping_ABGL_LXX.tsv"))
    first_occ_map = load_first_occ()
    alias_notes = load_aliases()
    overrides = load_overrides(ot_wid_to_abhl, nt_wid_to_abgl)

    def new_bucket():
        return {
            "en_tc": Counter(),
            "name_type": Counter(),
            "category": Counter(),
            "meaning": Counter(),
            "exlbp": Counter(),
            "exlbl": Counter(),
            "alias_groups": set(),
            "lexemes": Counter(),
            "first_ref": None,
            "count": 0,
            "heb_source": None,
        }

    abhl_prof = defaultdict(new_bucket)
    abgl_prof = defaultdict(new_bucket)
    alias_members = defaultdict(set)  # alias_group -> set of (aid, en, lex)

    # Index OT v6 rows by (b, c, v) for LXX proper-name bridging
    ot_bcv_names = defaultdict(list)

    with open(V6_MAP, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 24:
                continue
            wid = int(p[0])
            b, c, v = int(p[2]), int(p[3]), int(p[4])
            lex = p[6].strip()
            en, tc = p[8].strip(), p[9].strip()
            ntype = p[10].strip()
            bp, bl = p[11].strip(), p[12].strip()
            m_en, m_tc, m_conf = p[17].strip(), p[18].strip(), p[19].strip()
            cat = p[20].strip()
            alias_g = p[23].strip()

            is_ot = b <= 39
            aid = ot_wid_to_abhl.get(wid) if is_ot else nt_wid_to_abgl.get(wid)
            if not aid:
                continue
            prof = abhl_prof[aid] if is_ot else abgl_prof[aid]
            prof["count"] += 1
            if en:
                prof["en_tc"][(en, tc)] += 1
            if ntype:
                prof["name_type"][ntype] += 1
            if cat:
                prof["category"][cat] += 1
            if m_en or m_tc:
                prof["meaning"][(m_en, m_tc, m_conf)] += 1
            if bp:
                for x in bp.split(";"):
                    if x.strip():
                        prof["exlbp"][x.strip()] += 1
            if bl:
                for x in bl.split(";"):
                    if x.strip():
                        prof["exlbl"][x.strip()] += 1
            if alias_g:
                prof["alias_groups"].add(alias_g)
                alias_members[alias_g].add((aid, en, lex))
            if lex:
                prof["lexemes"][lex] += 1
            if prof["first_ref"] is None:
                le_tokens = [t.strip() for t in p[16].split(",") if t.strip()]
                for tok in le_tokens:
                    fo = first_occ_map.get(tok)
                    if fo:
                        prof["first_ref"] = fo
                        break

            if is_ot and en:
                ot_bcv_names[(b, c, v)].append((aid, lex, norm_en(en), en, tc))

    # Bridge LXX-only capitalized proper nouns in ABGL to OT ABHL profiles via (Book, Chapter, Verse) + English gloss
    lxx_conn = sqlite3.connect(f"file:{LXX_DB}?mode=ro", uri=True)
    lxx_rows = lxx_conn.execute(
        "SELECT WordID, Book, Chapter, Verse, Lexeme, Interlinear, LiteralTranslation "
        "FROM morphology WHERE Book <= 39"
    ).fetchall()
    lxx_conn.close()

    lxx_votes = defaultdict(Counter)  # abgl_id -> Counter((abhl_id, en, tc))
    for wid, b, c, v, lex, inter, lit_tr in lxx_rows:
        if not lex or not lex[0].isupper():
            continue
        abgl_id = lxx_wid_to_abgl.get(wid)
        if not abgl_id or abgl_id in abgl_prof:
            continue
        cands = ot_bcv_names.get((b, c, v))
        if not cands:
            continue
        q1 = norm_en(inter)
        q2 = norm_en(lit_tr)
        if not q1 and not q2:
            continue
        for abhl_id, hlex, en_norm, en_raw, tc_raw in cands:
            if en_norm and (en_norm == q1 or en_norm == q2):
                lxx_votes[abgl_id][(abhl_id, en_raw, tc_raw)] += 1

    lxx_bridged = 0
    for abgl_id, vc in lxx_votes.items():
        (top_abhl, top_en, top_tc), top_cnt = vc.most_common(1)[0]
        total_v = sum(vc.values())
        if top_cnt / total_v >= 0.6:
            src = abhl_prof[top_abhl]
            dst = abgl_prof[abgl_id]
            dst["en_tc"][(top_en, top_tc)] = top_cnt
            dst["name_type"] = Counter(src["name_type"])
            dst["category"] = Counter(src["category"])
            dst["meaning"] = Counter(src["meaning"])
            dst["exlbp"] = Counter(src["exlbp"])
            dst["exlbl"] = Counter(src["exlbl"])
            dst["first_ref"] = src["first_ref"]
            dst["count"] = top_cnt
            hlex = src["lexemes"].most_common(1)[0][0] if src["lexemes"] else ""
            dst["heb_source"] = (top_abhl, hlex)
            lxx_bridged += 1

    print(
        f"Profiles built: ABHL={len(abhl_prof):,}, ABGL={len(abgl_prof):,} "
        f"(NT direct={len(abgl_prof) - lxx_bridged:,}, LXX-bridged={lxx_bridged:,})"
    )
    return abhl_prof, abgl_prof, alias_members, alias_notes, overrides


def render_onomastic_html(aid: str, prof: dict, alias_members: dict, alias_notes: dict, overrides: dict) -> str:
    bits = []
    if prof["en_tc"]:
        (en, tc), _ = prof["en_tc"].most_common(1)[0]
        name_str = f"<b>{html.escape(en)}</b>" + (f" ({html.escape(tc)})" if tc else "")
        cat = prof["category"].most_common(1)[0][0] if prof["category"] else (
            prof["name_type"].most_common(1)[0][0] if prof["name_type"] else ""
        )
        line = f"<b>Standard Name:</b> {name_str}"
        if cat:
            line += f" · <i>{html.escape(cat)}</i>"
        if prof["first_ref"]:
            fb, fc, fv, fref = prof["first_ref"]
            line += f" · First occurrence: {bcv_link(fb, fc, fv, fref)}"
        bits.append(line)

    if prof.get("heb_source"):
        h_aid, h_lex = prof["heb_source"]
        bits.append(
            f'<b>Hebrew Source:</b> <heb><entry onclick="abhlid(\'{h_aid}\')">{html.escape(h_lex)}</entry></heb> '
            f'(<entry onclick="abhlid(\'{h_aid}\')">{h_aid}</entry>)'
        )

    if prof["meaning"]:
        (m_en, m_tc, m_conf), _ = prof["meaning"].most_common(1)[0]
        m_str = html.escape(m_en)
        if m_tc:
            m_str += f" ({html.escape(m_tc)})"
        if m_conf:
            m_str += f" <small>[{html.escape(m_conf)}]</small>"
        bits.append(f"<b>Curated Name Meaning:</b> {m_str}")

    # Aliases / renamings
    alias_links = []
    for ag in sorted(prof["alias_groups"]):
        siblings = sorted(x for x in alias_members.get(ag, ()) if x[0] != aid)
        if siblings:
            note = alias_notes.get(ag, "")
            sib_html = []
            for s_aid, s_en, s_lex in siblings[:3]:
                handler = "abhlid" if s_aid.startswith("ABHL") else "abglid"
                tag = "heb" if s_aid.startswith("ABHL") else "grk"
                sib_html.append(
                    f'<{tag}><entry onclick="{handler}(\'{s_aid}\')">{html.escape(s_lex)}</entry></{tag}> '
                    f'({html.escape(s_en)})'
                )
            txt = ", ".join(sib_html)
            if note:
                txt += f" — <i>{html.escape(note)}</i>"
            alias_links.append(txt)
    if alias_links:
        bits.append("<b>Aliases / Renamings:</b> " + "; ".join(alias_links))

    # Contextual verse-level name overrides (summarized concisely)
    if aid in overrides:
        main_en = prof["en_tc"].most_common(1)[0][0][0] if prof["en_tc"] else ""
        var_bits = []
        for (o_en, o_tc), refs in sorted(overrides[aid].items(), key=lambda x: -len(x[1])):
            if o_en == main_en:
                continue
            sample = ", ".join(bcv_link(b, c, v) for b, c, v in refs[:3])
            lbl = f"<i>{html.escape(o_en)}</i>" + (f"/{html.escape(o_tc)}" if o_tc else "")
            var_bits.append(f"{lbl} ({len(refs)}×, e.g., {sample})")
            if len(var_bits) >= 3:
                break
        if var_bits:
            bits.append("<b>Contextual Name Variants:</b> " + "; ".join(var_bits))

    if not bits:
        return ""
    return "<p><b>Onomastic Profile (v1.1):</b><br>" + "<br>".join(bits) + "</p>"


def enrich_tsv(name: str, profiles: dict, alias_members: dict, alias_notes: dict, overrides: dict):
    tsv_path = os.path.join(AB_DIR, f"{name}.tsv")
    tmp_path = tsv_path + ".tmp"
    total = 0
    enriched = 0
    exlb_added = 0

    with open(tsv_path, encoding="utf-8") as fin, open(tmp_path, "w", encoding="utf-8") as fout:
        fout.write(fin.readline())
        for line in fin:
            line = line.rstrip("\r\n")
            if not line:
                continue
            cols = line.split("\t")
            if len(cols) < 4:
                fout.write(line + "\n")
                continue
            total += 1
            eid, es, lex, content = cols[0], cols[1], cols[2], cols[3]

            # Idempotent cleanup of any prior v1.1 Onomastic Profile or People/Locations xrefs
            content = re.sub(r"<p><b>Onomastic Profile \(v1\.1\):</b>.*?</p>", "", content, flags=re.DOTALL)
            content = re.sub(r"\s*\|\s*<b>(?:People|Locations):</b>[^<]*(?:<entry[^>]*>[^<]*</entry>(?:,\s*)?)*", "", content)

            if eid in profiles:
                prof = profiles[eid]
                ono_html = render_onomastic_html(eid, prof, alias_members, alias_notes, overrides)
                if ono_html:
                    inserted = False
                    for marker in (
                        "<p><b>Morphological &amp; Syntactic Paradigm:</b>",
                        "<p><b>Stem (Binyan)",
                        "<p><b>New Testament (NT) Context",
                        "<p><b>Septuagint (LXX) Context",
                        "<hr><p><b>Cross-References:</b>",
                    ):
                        if marker in content:
                            content = content.replace(marker, ono_html + marker, 1)
                            inserted = True
                            break
                    if not inserted:
                        content += ono_html
                    enriched += 1

                # Append exlbpID (People) and exlblID (Locations) to Cross-References footer
                extra_xrefs = []
                if prof["exlbp"]:
                    ids = [x for x, _ in prof["exlbp"].most_common(4)]
                    extra_xrefs.append(
                        "<b>People:</b> " + ", ".join(f'<entry onclick="exlbp(\'{i}\')">{i}</entry>' for i in ids)
                    )
                if prof["exlbl"]:
                    ids = [x for x, _ in prof["exlbl"].most_common(4)]
                    extra_xrefs.append(
                        "<b>Locations:</b> " + ", ".join(f'<entry onclick="exlbl(\'{i}\')">{i}</entry>' for i in ids)
                    )
                if extra_xrefs and "<hr><p><b>Cross-References:</b>" in content:
                    suffix = " | " + " | ".join(extra_xrefs)
                    # Insert right before closing </p> of Cross-References
                    idx = content.rfind("</p>")
                    if idx != -1:
                        content = content[:idx] + suffix + content[idx:]
                        exlb_added += 1

            content = content.replace("\t", " ").replace("\n", " ")
            fout.write(f"{eid}\t{es}\t{lex}\t{content}\n")

    os.replace(tmp_path, tsv_path)
    print(f"{name}.tsv enriched (v1.1): total={total:,}, onomastic_profiles={enriched:,}, exlb_xrefs={exlb_added:,}")


def main():
    t0 = time.time()
    abhl_prof, abgl_prof, alias_members, alias_notes, overrides = build_onomastic_profiles()
    enrich_tsv("ABHL", abhl_prof, alias_members, alias_notes, overrides)
    enrich_tsv("ABGL", abgl_prof, alias_members, alias_notes, overrides)
    print(f"Enrichment finished in {time.time() - t0:.2f}s. Recompiling .lexicon SQLite databases...")
    subprocess.run([sys.executable, COMPILER_SCRIPT], check=True)


if __name__ == "__main__":
    main()
