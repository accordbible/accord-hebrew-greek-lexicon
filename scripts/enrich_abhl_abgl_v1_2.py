#!/usr/bin/env python3
"""v1.2 Enrichment: Integrate Accord Bible Translation (ABT) contextual renderings
with clickable verse citations, add Hapax/LXX provenance notes, and export
diagnostic dossiers for high-tier review and translation error auditing.

Inputs (read-only):
  - /home/eliran/dev/LXX-Rahlfs-1935/28_Refine_Translation_HebrewOT_GreekNT_Gemini/outputs/morphology_refined.tsv
  - /home/eliran/biblemate/data/morphologyLXX.sqlite (RefinedTranslation)
  - lexicons/ABHL_ABGL/mapping_ABHL.tsv, mapping_ABGL.tsv, mapping_ABGL_LXX.tsv

Updates (idempotent):
  - lexicons/ABHL_ABGL/ABHL.tsv
  - lexicons/ABHL_ABGL/ABGL.tsv
  - Recompiles ABHL.lexicon & ABGL.lexicon via scripts/compile_abhl_abgl_lexicons.py
"""

import html
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from collections import Counter, defaultdict

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AB_DIR = os.path.join(REPO_ROOT, "lexicons", "ABHL_ABGL")
REFINED_TSV = "/home/eliran/dev/LXX-Rahlfs-1935/28_Refine_Translation_HebrewOT_GreekNT_Gemini/outputs/morphology_refined.tsv"
LXX_DB = "/home/eliran/biblemate/data/morphologyLXX.sqlite"
COMPILER_SCRIPT = os.path.join(REPO_ROOT, "scripts", "compile_abhl_abgl_lexicons.py")
SCRATCH = "/home/eliran/.gemini/antigravity/brain/280e1f7d-ed9a-4ab3-adaa-bd38f4924dbc/scratch"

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
    70: "Bar", 72: "PrAzar", 73: "Bel", 75: "Sus", 76: "1Esdr", 77: "1Esdr", 78: "AddEsth",
    79: "EpJer", 80: "Jdt", 81: "1Macc", 82: "2Macc", 83: "3Macc", 84: "4Macc", 85: "PrMan",
    87: "Sir", 88: "Tob", 89: "Wis", 90: "PsSol", 91: "Od",
}

# Leading/trailing function words stripped when clustering contextual English senses
_LEAD_FN_RE = re.compile(
    r"^(?:(?:and|but|or|for|so|then|that|which|who|whom|whose|in|on|at|to|from|of|by|with|into|unto|upon|over|under|through|as|than)\s+)*"
    r"(?:(?:the|a|an|this|that|these|those|my|your|his|her|its|our|their|some|any|no)\s+)*",
    re.IGNORECASE,
)
_TRAIL_FN_RE = re.compile(r"\s+(?:of|to|in|on|at|for|with|from|by)$", re.IGNORECASE)
_CLEAN_PUNCT_RE = re.compile(r"^[\s.,;:!?\"'“”‘’()\[\]—–-]+|[\s.,;:!?\"'“”‘’()\[\]—–-]+$")


def bcv_link(b: int, c: int, v: int) -> str:
    return f'<ref onclick="bcv({b},{c},{v})">{BOOK_ABBR.get(b, f"Bk{b}")} {c}:{v}</ref>'


def norm_sense_phrase(raw: str) -> str:
    s = _CLEAN_PUNCT_RE.sub("", (raw or "").strip())
    if not s:
        return ""
    s_low = s.lower()
    # Keep short function words intact if the whole rendering IS a function word
    if len(s_low.split()) == 1:
        return s_low
    s2 = _LEAD_FN_RE.sub("", s_low).strip()
    s2 = _TRAIL_FN_RE.sub("", s2).strip()
    s2 = _CLEAN_PUNCT_RE.sub("", s2)
    return s2 if s2 else s_low


def load_wid_map(fname: str) -> dict[int, str]:
    out = {}
    with open(os.path.join(AB_DIR, fname), encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 7:
                out[int(p[0])] = p[6].strip()
    return out


def aggregate_abt_renderings():
    ot_map = load_wid_map("mapping_ABHL.tsv")
    nt_map = load_wid_map("mapping_ABGL.tsv")
    lxx_map = load_wid_map("mapping_ABGL_LXX.tsv")

    # aid -> sense_phrase -> {"cnt": int, "refs": list[(b,c,v)]}
    abhl_senses = defaultdict(lambda: defaultdict(lambda: {"cnt": 0, "refs": []}))
    abgl_nt_senses = defaultdict(lambda: defaultdict(lambda: {"cnt": 0, "refs": []}))
    abgl_lxx_senses = defaultdict(lambda: defaultdict(lambda: {"cnt": 0, "refs": []}))

    # Load verified morphology_corrected.tsv overrides (if present) in memory
    corrected_map = {}
    corr_path = os.path.join(AB_DIR, "morphology_corrected.tsv")
    if os.path.exists(corr_path):
        import csv as _csv
        with open(corr_path, encoding="utf-8", newline="") as cf:
            cr = _csv.reader(cf, delimiter="\t")
            _hdr = next(cr, None)
            for crow in cr:
                if len(crow) >= 12 and crow[11].strip():
                    corrected_map[crow[0].strip()] = crow[11].strip()
        print(f"Loaded {len(corrected_map):,} verified translation overrides from morphology_corrected.tsv")

    with open(REFINED_TSV, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 6:
                continue
            gid = p[0].strip()
            b, wid, c, v, tr = int(p[1]), int(p[2]), int(p[3]), int(p[4]), p[5].strip()
            if gid in corrected_map:
                tr = corrected_map[gid]
            phrase = norm_sense_phrase(tr)
            if not phrase:
                continue
            if b <= 39:
                aid = ot_map.get(wid)
                if aid:
                    slot = abhl_senses[aid][phrase]
                    slot["cnt"] += 1
                    if len(slot["refs"]) < 2 and (not slot["refs"] or slot["refs"][-1] != (b, c, v)):
                        slot["refs"].append((b, c, v))
            else:
                aid = nt_map.get(wid)
                if aid:
                    slot = abgl_nt_senses[aid][phrase]
                    slot["cnt"] += 1
                    if len(slot["refs"]) < 2 and (not slot["refs"] or slot["refs"][-1] != (b, c, v)):
                        slot["refs"].append((b, c, v))

    # LXX RefinedTranslation from morphologyLXX.sqlite
    lconn = sqlite3.connect(f"file:{LXX_DB}?mode=ro", uri=True)
    for wid, b, c, v, tr in lconn.execute("SELECT WordID, Book, Chapter, Verse, RefinedTranslation FROM morphology"):
        phrase = norm_sense_phrase(tr or "")
        if not phrase:
            continue
        aid = lxx_map.get(wid)
        if aid:
            slot = abgl_lxx_senses[aid][phrase]
            slot["cnt"] += 1
            if len(slot["refs"]) < 2 and (not slot["refs"] or slot["refs"][-1] != (b, c, v)):
                slot["refs"].append((b, c, v))
    lconn.close()

    print(
        f"ABT renderings aggregated: ABHL={len(abhl_senses):,}, "
        f"ABGL_NT={len(abgl_nt_senses):,}, ABGL_LXX={len(abgl_lxx_senses):,}"
    )
    return abhl_senses, abgl_nt_senses, abgl_lxx_senses


def render_abt_block(label: str, sense_dict: dict) -> str:
    if not sense_dict:
        return ""
    ranked = sorted(sense_dict.items(), key=lambda x: (-x[1]["cnt"], x[0]))[:8]
    items = []
    for phrase, info in ranked:
        refs = ", ".join(bcv_link(b, c, v) for b, c, v in info["refs"][:2])
        items.append(f"<i>{html.escape(phrase)}</i> ({info['cnt']}×; {refs})")
    return f"<b>{label}:</b> " + " · ".join(items)


def build_provenance_note(name: str, es: str, content: str) -> str:
    """Add concise scholarly provenance note for 1x non-name hapax legomena and unmapped LXX transliterations."""
    is_proper = ("Proper Noun" in content[:240]) or ("Onomastic Profile" in content)
    if name == "ABHL":
        if not is_proper and "<b>1×</b>" in content[:240]:
            return (
                "<p><small><b>Provenance Note:</b> Single-attestation OT <i>hapax legomenon</i> (1×); "
                "consult the linked <i>HALOT</i>, <i>BDBE</i>, or <i>CHALOT</i> entries below for "
                "comparative Semitic and text-critical discussions.</small></p>"
            )
    else:
        if not is_proper and ("NT only</b> (1×" in content[:260] or "LXX only</b> (1×" in content[:260]):
            if not es and "LXX only" in content[:260]:
                return (
                    "<p><small><b>Provenance Note:</b> Rare LXX-only form/transliteration (1×, no standard Strong's entry); "
                    "verify against the Septuagint verse context and linked <i>LSJ</i> entry where available.</small></p>"
                )
            return (
                "<p><small><b>Provenance Note:</b> Single-attestation biblical Greek <i>hapax legomenon</i> (1×); "
                "consult the linked <i>BDAG</i> or <i>LSJ</i> entries below for text-critical and classical parallels.</small></p>"
            )
        if not is_proper and not es and "LXX only" in content[:260]:
            return (
                "<p><small><b>Provenance Note:</b> LXX-only vocabulary/transliteration without a standard Strong's code; "
                "cross-check against the linked <i>LSJ</i> entry and Septuagint textual context.</small></p>"
            )
    return ""


def enrich_tsv(name: str, primary_senses: dict, secondary_senses: dict | None = None):
    tsv_path = os.path.join(AB_DIR, f"{name}.tsv")
    tmp_path = tsv_path + ".tmp"
    total = abt_added = prov_added = 0
    abt_summary_cache = {}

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

            # Idempotent cleanup of prior v1.2 blocks
            content = re.sub(r"<p><b>Accord Bible Contextual Renderings:</b>.*?</p>", "", content, flags=re.DOTALL)
            content = re.sub(r"<p><small><b>Provenance Note:</b>.*?</small></p>", "", content, flags=re.DOTALL)

            abt_lines = []
            if name == "ABHL":
                sd = primary_senses.get(eid)
                if sd:
                    abt_lines.append(render_abt_block("OT (ABT)", sd))
                    abt_summary_cache[eid] = [
                        (k, v["cnt"], [f"{BOOK_ABBR.get(b, b)} {c}:{v2}" for b, c, v2 in v["refs"]])
                        for k, v in sorted(sd.items(), key=lambda x: -x[1]["cnt"])[:8]
                    ]
            else:
                sd_nt = primary_senses.get(eid)
                sd_lxx = secondary_senses.get(eid) if secondary_senses else None
                if sd_nt:
                    abt_lines.append(render_abt_block("NT (ABT)", sd_nt))
                if sd_lxx:
                    abt_lines.append(render_abt_block("LXX (Accord LXX)", sd_lxx))
                if sd_nt or sd_lxx:
                    abt_summary_cache[eid] = {
                        "nt": [
                            (k, v["cnt"], [f"{BOOK_ABBR.get(b, b)} {c}:{v2}" for b, c, v2 in v["refs"]])
                            for k, v in sorted((sd_nt or {}).items(), key=lambda x: -x[1]["cnt"])[:6]
                        ],
                        "lxx": [
                            (k, v["cnt"], [f"{BOOK_ABBR.get(b, b)} {c}:{v2}" for b, c, v2 in v["refs"]])
                            for k, v in sorted((sd_lxx or {}).items(), key=lambda x: -x[1]["cnt"])[:6]
                        ],
                    }

            if abt_lines:
                abt_html = "<p><b>Accord Bible Contextual Renderings:</b><br>" + "<br>".join(abt_lines) + "</p>"
                inserted = False
                for marker in (
                    "<p><b>Onomastic Profile (v1.1):</b>",
                    "<p><b>Morphological &amp; Syntactic Paradigm:</b>",
                    "<p><b>Stem (Binyan)",
                    "<p><b>New Testament (NT) Context",
                    "<p><b>Septuagint (LXX) Context",
                    "<hr><p><b>Cross-References:</b>",
                ):
                    if marker in content:
                        content = content.replace(marker, abt_html + marker, 1)
                        inserted = True
                        break
                if not inserted:
                    content += abt_html
                abt_added += 1

            prov_html = build_provenance_note(name, es, content)
            if prov_html:
                if "<hr><p><b>Cross-References:</b>" in content:
                    content = content.replace("<hr><p><b>Cross-References:</b>", prov_html + "<hr><p><b>Cross-References:</b>", 1)
                else:
                    content += prov_html
                prov_added += 1

            content = content.replace("\t", " ").replace("\n", " ")
            fout.write(f"{eid}\t{es}\t{lex}\t{content}\n")

    os.replace(tmp_path, tsv_path)
    os.makedirs(SCRATCH, exist_ok=True)
    with open(os.path.join(SCRATCH, f"{name.lower()}_abt_senses.json"), "w", encoding="utf-8") as jf:
        json.dump(abt_summary_cache, jf, ensure_ascii=False)
    print(f"{name}.tsv v1.2 enriched: total={total:,}, abt_renderings={abt_added:,}, provenance_notes={prov_added:,}")


def main():
    t0 = time.time()
    abhl_senses, abgl_nt_senses, abgl_lxx_senses = aggregate_abt_renderings()
    enrich_tsv("ABHL", abhl_senses)
    enrich_tsv("ABGL", abgl_nt_senses, abgl_lxx_senses)
    print(f"Phase 1 finished in {time.time()-t0:.2f}s. Recompiling .lexicon DBs...")
    subprocess.run([sys.executable, COMPILER_SCRIPT], check=True)


if __name__ == "__main__":
    main()
